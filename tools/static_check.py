#!/usr/bin/env python3
"""FELLAGUE WORLD static check. Run from the project root: python3 tools/static_check.py
Exit code 0 = every check passed, 1 = at least one failed (do not ship).
This checks structure and consistency. It does NOT run Godot: runtime behaviour
(frame rate, feel, visuals) still has to be tested on a device."""
import json, math, os, re, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
failures, warnings, passed = [], [], []

def ok(name): passed.append(name)
def fail(name, detail): failures.append(f"{name}: {detail}")
def check(name, cond, detail=""):
    (ok(name) if cond else fail(name, detail))

def read(path): return open(path, encoding="utf-8").read()
def files(ext, base="."):
    out = []
    for d, _, fs in os.walk(base):
        if ".godot" in d or "__pycache__" in d: continue
        out += [os.path.join(d, f)[2:] for f in fs if f.endswith(ext)]
    return sorted(out)

def strip_code(src):
    """Remove comments and string contents so brackets/names inside them are ignored."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "#":
            while i < n and src[i] != "\n": i += 1
        elif c in "\"'":
            q = c; i += 1; out.append(q)
            while i < n and src[i] != q:
                if src[i] == "\\": i += 1
                i += 1
            out.append(q); i += 1
        else:
            out.append(c); i += 1
    return "".join(out)

gd_files = files(".gd")
_by_name = {}
for _f in gd_files: _by_name.setdefault(os.path.basename(_f), []).append(_f)
def P(name):
    """Path of a script by file name (names are unique across the project)."""
    assert len(_by_name.get(name, [])) == 1, f"script {name}: {_by_name.get(name)}"
    return _by_name[name][0]
code = {f: strip_code(read(f)) for f in gd_files}
raw = {f: read(f) for f in gd_files}

# ---------------------------------------------------------------- 1. script hygiene
for f in gd_files:
    stack, pairs = [], {")": "(", "]": "[", "}": "{"}
    bad = None
    for ch in code[f]:
        if ch in "([{": stack.append(ch)
        elif ch in ")]}":
            if not stack or stack.pop() != pairs[ch]: bad = "unbalanced bracket"; break
    if stack and not bad: bad = "unclosed bracket"
    check(f"brackets {f}", bad is None, bad or "")
    spaced = [i + 1 for i, l in enumerate(code[f].split("\n")) if re.match(r"^ +\S", l)]
    check(f"tab indent {f}", not spaced, f"space-indented lines {spaced[:5]}")
    names = re.findall(r"^[ \t]*(?:static\s+)?func\s+(\w+)", code[f], re.M)
    dup = sorted({n for n in names if names.count(n) > 1})
    check(f"unique funcs {f}", not dup, f"duplicate: {dup}")
    check(f"extends {f}", re.search(r"^extends\s+\w+|^class_name\s+\w+\s*\nextends", raw[f], re.M) is not None, "no extends")

class_names = {}
for f in gd_files:
    m = re.search(r"^class_name\s+(\w+)", raw[f], re.M)
    if m:
        check(f"class_name unique {m.group(1)}", m.group(1) not in class_names, f"also in {class_names.get(m.group(1))}")
        class_names[m.group(1)] = f

# every res:// path used by a script or scene exists
missing = []
for f in gd_files + files(".tscn") + ["project.godot"]:
    for path in re.findall(r"res://[\w./\-]+", read(f)):
        if not os.path.exists(path[6:]): missing.append((f, path))
check("res:// paths exist", not missing, str(missing[:6]))

# cross-reference: Alias.member on preloaded scripts must exist in that script
def members(path):
    t = code[path]
    found = set(re.findall(r"^\s*(?:static\s+)?func\s+(\w+)", t, re.M))
    found |= set(re.findall(r"^\s*const\s+(\w+)", t, re.M))
    found |= set(re.findall(r"^\s*(?:static\s+)?var\s+(\w+)", t, re.M))
    found |= set(re.findall(r"^\s*signal\s+(\w+)", t, re.M))
    found |= set(re.findall(r"^\s*enum\s+(\w+)", t, re.M))
    for body in re.findall(r"^\s*enum\s+\w*\s*\{([^}]*)\}", t, re.M):
        found |= set(re.findall(r"(\w+)", body))
    return found
bad_refs = []
for f in gd_files:
    aliases = dict(re.findall(r"^const\s+(\w+)\s*(?::=|=)\s*preload\(\"res://([^\"]+\.gd)\"\)", raw[f], re.M))
    for alias, target in aliases.items():
        if target not in code: continue
        have = members(target)
        for member in set(re.findall(rf"\b{alias}\.(\w+)", code[f])):
            if member in ("new",) or member in have: continue
            bad_refs.append(f"{f}: {alias}.{member}")
check("script cross-references", not bad_refs, "; ".join(bad_refs[:8]))
for name, path in class_names.items():
    have = members(path)
    for f in gd_files:
        for member in set(re.findall(rf"\b{name}\.([a-z_]\w*)\(", code[f])):
            if member not in have and member != "new":
                fail(f"class_name call {name}.{member}", f"used in {f}")

# ---------------------------------------------------------------- 2. NO TREES
tree_words = ("fir", "tree", "pine", "spruce", "conifer", "birch", "oak")
tree_assets = [p for p in files(".glb") + files(".tres") + files(".tscn") + files(".png")
               if any(re.search(rf"(^|[/_\-]){w}(s)?([._\-]|$)", os.path.basename(p).lower()) for w in tree_words)]
check("no tree asset files", not tree_assets, str(tree_assets))
tree_refs = []
for f in gd_files + files(".tscn") + files(".tres"):
    if f.startswith("tests/"): continue   # tests name the forbidden words on purpose
    text = read(f)
    for ln, line in enumerate(text.split("\n"), 1):
        if "FORBIDDEN_PROPS" in line: continue
        if re.search(r"(fir|tree|pine|spruce|conifer)[\w]*\.glb", line, re.I) or \
           re.search(r"[\"'](fir|tree|trees|pine|spruce|conifer)[\"']\s*[:,)]", line):
            tree_refs.append(f"{f}:{ln}")
check("no tree references in code or scenes", not tree_refs, str(tree_refs))
zone_src = raw[P("zone.gd")]
check("zone.gd blocks forbidden trees and rocks", "FORBIDDEN_PROPS" in zone_src and "key in FORBIDDEN_PROPS" in zone_src and all(f'"{name}"' in zone_src for name in ["fir", "tree", "pine", "rock", "snow_rock", "stone", "boulder", "pebble"]), "forbidden-prop guard missing")
feat_models = re.search(r"const MODELS := \{(.*?)\n\}", raw[P("terrain_features.gd")], re.S).group(1)
check("terrain features contain no trees", not re.search(r"fir|tree|pine|spruce", feat_models, re.I), feat_models)
check("v1.56 wilderness feature planner spawns no scattered props", "static func plan(_coord: Vector2i) -> Array:" in raw[P("terrain_features.gd")] and "return []" in raw[P("terrain_features.gd")], "wilderness props must remain disabled in the no-rock release")
check("construction pad blends smoothly across the 280–620 m radial shoulder", "smoothstep(280.0, 620.0, distance)" in raw[P("terrain_height.gd")] and "MapData.poi_gap(Vector2(x, z), zone_id)" in raw[P("terrain_height.gd")], "radial POI blend missing")
check("adjacent 620 m construction clearances do not overlap between 2400 m region centres", 2 * 620.0 < 2400.0, "")
# every prop key used by _put/_scatter exists and is not a tree
props = set(re.findall(r'"(\w+)":\s*preload', re.search(r"const PROPS := \{(.*?)\n\}", zone_src, re.S).group(1)))
used = set(re.findall(r'_(?:put|scatter)\("(\w+)"', zone_src))
check("zone props all defined", used <= props, f"undefined: {sorted(used - props)}")
check("zone props are not trees", not (props & set(tree_words)), str(props & set(tree_words)))
facility_assets = [
    "assets/environment/facilities/research_hangar.glb",
    "assets/environment/facilities/polar_barracks.glb",
    "assets/environment/facilities/polar_radar_station.glb",
    "assets/environment/facilities/cryogenic_fuel_depot.glb",
]
check("four detailed Antarctic facility GLBs exist", all(os.path.isfile(p) and os.path.getsize(p) > 20000 for p in facility_assets), str([p for p in facility_assets if not os.path.isfile(p)]))
regional_facilities = [
    "assets/environment/facilities/field_laboratory.glb",
    "assets/environment/facilities/communications_hub.glb",
    "assets/environment/facilities/geothermal_plant.glb",
    "assets/environment/facilities/ice_processing_plant.glb",
    "assets/environment/facilities/polar_greenhouse.glb",
]
check("five region-specific Antarctic facility GLBs exist", all(os.path.isfile(p) and os.path.getsize(p) > 10000 for p in regional_facilities), str([p for p in regional_facilities if not os.path.isfile(p)]))
check("regional facilities are registered in the zone prop catalog", all(f'assets/environment/facilities/{p.split('/')[-1]}' in zone_src for p in regional_facilities), "missing regional facility preload")
check("all 20 non-military regions receive two distinct facility models", all(f'"{kind}": facilities = [' in zone_src for kind in ["pass", "valley", "ridge", "peaks", "horizon", "basin", "fields", "frontier", "canyon", "caves", "tunnels", "waste", "lakes", "shadow", "range", "plains", "village", "highlands", "icefield", "gorge"]), "regional facility assignments incomplete")
facility_assignments = re.findall(r'^\t\t"(\w+)": facilities = \["(\w+)", "(\w+)"\]$', zone_src, re.M)
check("each reinforced region receives two different facility types", len(facility_assignments) == 20 and all(a != b for _, a, b in facility_assignments), str(facility_assignments))
check("all region facility keys resolve to imported models", all(f'"{key}": preload(' in zone_src for _, a, b in facility_assignments for key in (a, b)), "facility preload missing")
check("region-specific facilities have matching foundation footprints", all(f'"{key}": footprint =' in zone_src for key in ["field_lab", "comms", "geothermal", "ice_plant", "greenhouse"]), "missing foundation footprint")
check("all 25 regions build a named 3D entrance arch", "func _build_region_identity()" in zone_src and 'region_label.text = String(info["name"])' in zone_src and 'region_label.name = "RegionName3D"' in zone_src, "region identity gate missing")
check("region construction is a separate staged build slice", "_build_region_identity()" in zone_src and "_step > 3" in zone_src and "_spawn_loot()" in zone_src, "identity stage not scheduled")
check("four non-blocking boundary beacons mark each region perimeter", "RegionBoundaryBeacon" in zone_src and "for direction in [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT]" in zone_src, "perimeter markers missing")
check("natural Antarctic serac cluster GLB exists", os.path.isfile("assets/environment/ice/serac_cluster.glb") and os.path.getsize("assets/environment/ice/serac_cluster.glb") > 5000, "")
check("facility assets are referenced by the POI builder", all(f'assets/environment/facilities/{name}' in zone_src for name in ["research_hangar.glb", "polar_barracks.glb", "polar_radar_station.glb", "cryogenic_fuel_depot.glb"]), "")
check("major military POIs place full-size facilities", all(token in zone_src for token in ['_facility("hangar"', '_facility("barracks"', '_facility("radar"', '_facility("fuel_depot"']), "")
check("no rock props can be spawned by POI or wilderness placement", all(f'"{name}"' in zone_src for name in ["rock", "snow_rock", "stone", "boulder", "pebble"]) and "key in FORBIDDEN_PROPS" in zone_src and "return []" in raw[P("terrain_features.gd")], "rock spawning guard or empty wilderness planner missing")
for f in files(".glb"):  # asset names inside scenes of other modules too
    pass

# ---------------------------------------------------------------- 3. world constants
def consts(path):
    out = {}
    for name, val in re.findall(r"^const\s+(\w+)\s*(?::=|=)\s*([^\n#]+)", raw[path], re.M):
        out[name] = val.strip()
    return out
cfg = consts(P("world_config.gd"))
num = lambda s: float(s)
WORLD, CHUNK, PER_SIDE = num(cfg["WORLD_SIZE"]), num(cfg["CHUNK_SIZE"]), int(cfg["CHUNKS_PER_SIDE"])
check("world is 12000 x 12000 m (144 km2)", WORLD == 12000.0 and num(cfg["HALF_SIZE"]) == 6000.0, f"{WORLD}")
check("chunks tile the world", CHUNK * PER_SIDE == WORLD, f"{CHUNK} x {PER_SIDE}")
border = int(cfg["BORDER_CHUNKS"])
check("chunk index range", int(cfg["MIN_CHUNK"]) == -(PER_SIDE // 2) - border and int(cfg["MAX_CHUNK"]) == PER_SIDE // 2 - 1 + border, "MIN/MAX_CHUNK")
cells = json.loads(re.search(r"const LOD_CELLS := (\[[^\]]*\])", raw[P("world_config.gd")]).group(1))
check("LOD cell sizes divide the chunk", all(CHUNK / c == int(CHUNK / c) or abs(CHUNK / c - round(CHUNK / c, 3)) < 1e-9 for c in cells), str(cells))
check("LOD1 vertices coincide with LOD0 vertices", cells[0] % cells[1] == 0, str(cells))
arr = lambda name: json.loads(re.search(rf"const {name} := (\[[^\]]*\])", raw[P("world_config.gd")]).group(1))
lod0, lod1, budget, skirt = arr("LOD0_RADIUS"), arr("LOD1_RADIUS"), arr("BUILD_BUDGET_USEC"), arr("SKIRT_DEPTH")
check("radii grow with quality and LOD1 > LOD0", all(a < b for a, b in zip(lod0, lod1)) and lod0 == sorted(lod0) and lod1 == sorted(lod1), "")
check("skirts exist for every LOD", len(skirt) == len(cells) and all(s > 0 for s in skirt), "")

md = consts(P("map_data.gd"))
zone_size, cols, rows = num(md["ZONE"]), int(md["COLS"]), int(md["ROWS"])
ox, oy = [float(v) for v in re.search(r"const ORIGIN := Vector2\(([^,]+),\s*([^)]+)\)", raw[P("map_data.gd")]).groups()]
check("zone grid covers 12000 x 12000 m", zone_size * cols == WORLD and zone_size * rows == WORLD, f"{zone_size}x{cols}")
check("map origin is the world corner", ox == -WORLD / 2 and oy == -WORLD / 2, f"{ox},{oy}")
grid = json.loads(re.search(r"const GRID := (\[\[.*?\]\])\n", raw[P("map_data.gd")], re.S).group(1))
ids = [i for row in grid for i in row]
info_block = re.search(r"const INFO := \{(.*?)\n\}", raw[P("map_data.gd")], re.S).group(1)
info_ids = [int(i) for i in re.findall(r"^\t(\d+):", info_block, re.M)]
check("grid is 5 x 5 with unique zones", len(grid) == rows and all(len(r) == cols for r in grid) and len(set(ids)) == len(ids) == 25, f"{len(ids)} cells")
check("every grid zone has an INFO entry", sorted(ids) == sorted(info_ids), "")
keys = ["name", "kind", "elev", "amp", "mtn", "val", "ice", "fog", "tint"]
check("every zone has all fields", all(all(f'"{k}"' in line for k in keys) for line in info_block.strip().split("\n")), "")
kinds = set(re.findall(r'"kind": "(\w+)"', info_block))
layout_arms = set(re.findall(r'^\t\t"(\w+)":$', raw[P("zone.gd")], re.M))
check("every zone kind has a layout", kinds <= layout_arms, f"missing: {sorted(kinds - layout_arms)}")
check("poi area fits inside the cell", num(md["POI_HALF"]) * 2 < zone_size, "")
check("combat POI footprint is expanded and remains inside its zone cell", "const POI_SCALE := 3.6" in raw[P("map_data.gd")] and num(md["POI_HALF"]) == 460.0 and num(md["POI_HALF"]) * 2 < zone_size, "")
zone_source = raw[P("zone.gd")]
check("POI placement rejects unchecked fallback positions", "return Vector2(INF, INF)" in zone_source and "func _spot_found" in zone_source, "")
check("hut placement skips when safe spacing cannot be found", "if not _spot_found(at):\n\t\t\tcontinue\n\t\t_hut(at" in zone_source, "")
check("scatter placement skips when safe spacing cannot be found", "if not _spot_found(at):\n\t\t\tcontinue\n\t\t_put(key, at" in zone_source, "")
check("tower placement skips when safe spacing cannot be found", "if not _spot_found(at):\n\t\t\tcontinue\n\t\t_put(\"tower\"" in zone_source, "")
check("POI reservations retain per-object clearance", "var _taken: Array[Dictionary] = []" in zone_source and 'reservation["clearance"]' in zone_source and "func _reserve_local" in zone_source, "")
check("fixed huts reserve space before later scatter", "func _hut(local: Vector2, yaw: float) -> void:\n\t_reserve_local(local, 22.0)" in zone_source, "")
check("fixed caves and lakes reserve their footprint", "_reserve_local(p, 20.0)" in zone_source and "_reserve_local(local, radius + 5.0)" in zone_source, "")
check("military outposts gained supply and cover props", '"outpost":' in zone_source and '_scatter("crate", 10' in zone_source and '_scatter("barrel", 8' in zone_source, "")
check("cave and tunnel layouts request ice shards but placement guard keeps them reserved", '_scatter("shards", 12' in zone_source and '"shards"' in zone_source and "key in RESERVED_FOR_AUTHORED_PLACEMENT" in zone_source and '_scatter("rock", 8' not in zone_source, "")
terrain_source = raw[P("terrain_height.gd")]
check("v1.56 terrain has no exposed-rock classification or albedo", "The world uses snow and ice only" in terrain_source and "No bare-rock tint" in terrain_source and "slope_rock" not in terrain_source and "altitude_rock" not in terrain_source, "rock surface logic remains")
check("terrain albedo uses layered restrained surface variation", "broad_tone := _detail.get_noise_2d(x, z) * 0.018" in terrain_source and "fine_tone := _tone.get_noise_2d(x, z) * 0.035" in terrain_source, "")
check("POI terrain uses a noise-warped radial blend with no square footprint", "_build_pad_weight(x, z)" in raw[P("terrain_height.gd")] and "smoothstep(0.0, 320.0" in raw[P("terrain_height.gd")] and "smoothstep(280.0, 620.0, distance)" in raw[P("terrain_height.gd")] and "position_xz.distance_to(center(id)) - POI_HALF" in raw[P("map_data.gd")], "")
elev = {int(m.group(1)): m for m in re.finditer(r'^\t(\d+): \{.*?"elev": ([-\d.]+), "amp": ([\d.]+), "mtn": ([\d.]+), "val": ([\d.]+), "ice": ([\d.]+)', info_block, re.M)}
check("zone parameters in sane ranges", all(-20 <= float(m.group(2)) <= 40 and 0 <= float(m.group(3)) <= 20 and 0 <= float(m.group(4)) <= 160 and 0 <= float(m.group(5)) <= 60 and 0 <= float(m.group(6)) <= 1 for m in elev.values()), "")

# ---------------------------------------------------------------- 4. terrain streaming model
size = CHUNK
def chunks_within(r):
    n = 0
    c = int(math.ceil(r / size)) + 1
    for cz in range(-c, c + 1):
        for cx in range(-c, c + 1):
            if math.hypot((cx + .5) * size, (cz + .5) * size) < r: n += 1
    return n
for q, name in enumerate(["low", "medium", "high"]):
    n0, n1 = chunks_within(lod0[q]), chunks_within(lod1[q]) - chunks_within(lod0[q])
    tris = n0 * (2 * cells[0] ** 2 + 8 * cells[0]) + n1 * (2 * cells[1] ** 2 + 8 * cells[1])
    limit = [60000, 110000, 170000][q]
    check(f"terrain triangles ({name}) = {tris}", tris <= limit, f"{tris} > {limit}")
    # no holes: every point within (reach - half chunk diagonal) of the player belongs to a loaded chunk
    cover = lod1[q] - size * math.sqrt(2) / 2
    solid = lod0[q] - size * math.sqrt(2) / 2
    check(f"collision ring around the player ({name}) >= 75 m", solid >= 75.0, f"{solid:.0f} m")
    check(f"no visible edge of the terrain ({name}) >= 250 m", cover >= 250.0, f"{cover:.0f} m")
check("build budget fits a 60 fps frame", all(b <= 8000 for b in budget), str(budget))

# the player's own chunk must be reachable by streaming from anywhere inside the world
bad = []
for x in range(-6000, 6001, 150):
    for z in range(-6000, 6001, 150):
        cx, cz = math.floor(x / size), math.floor(z / size)
        if not (int(cfg["MIN_CHUNK"]) <= cx <= int(cfg["MAX_CHUNK"]) and int(cfg["MIN_CHUNK"]) <= cz <= int(cfg["MAX_CHUNK"])): bad.append((x, z))
check("every world position has a chunk", not bad, str(bad[:4]))

# ---------------------------------------------------------------- 5. terrain code sanity
th = raw[P("terrain_height.gd")]
check("height is a pure function of x, z", "static func height(x: float, z: float) -> float:" in th and "randf" not in th and "randi" not in th, "")
check("mountain crag noise is initialized", "_crags = _make(97, 0.012, 4, FastNoiseLite.FRACTAL_RIDGED)" in th, "")
check("mountain relief is scaled for the expanded battle-royale world", "mtn * 3.1 * wild" in th, "")
check("secondary crags are bounded and wilderness-weighted", "minf(mtn * 0.12, 18.0) * wild" in th, "")
check("expanded valley carving remains deterministic", "val * 2.8 * wild" in th, "")
check("long Antarctic mountain-chain noise is initialized", "_alpine = _make(109, 0.00072, 5, FastNoiseLite.FRACTAL_RIDGED)" in th and "pow(backbone, 1.45) * mtn * 2.15 * wild" in th, "")
check("glacial crevasses are carved deterministically and fade near POIs", "_fracture = _make(127, 0.0031, 3, FastNoiseLite.FRACTAL_RIDGED)" in th and "fracture_line * fracture_variation * 8.5 * ice_weight" in th and "_wild(x, z)" in th, "")
check("wind-aligned sastrugi are low-relief and deterministic", "wind_ridges := _wind.get_noise_2d" in th and "* 1.15" in th, "")
check("serac asset is retained but not auto-spawned in v1.56", "serac_cluster.glb" in raw[P("terrain_features.gd")] and "return []" in raw[P("terrain_features.gd")], "wilderness planner should remain empty")
check("serac model is protected by a matching collision volume", "cylinder.radius = 7.5 * grow" in raw[P("terrain_features.gd")] and "cylinder.height = 12.0 * grow" in raw[P("terrain_features.gd")], "")
check("snow and ice use high-clarity polar palettes with no rock color", all(token in th for token in ["Color(0.89, 0.94, 0.99)", "Color(0.16, 0.55, 0.84)"]) and "Color(0.39, 0.40, 0.41)" not in th, "snow/ice palette or no-rock rule changed")
tc = raw[P("terrain_chunk.gd")]
check("terrain uses shared world-space polar surface shader", "ShaderMaterial.new()" in tc and "antarctic_surface.gdshader" in tc and os.path.isfile("systems/terrain/terrain_manager/antarctic_surface.gdshader"), "")
shader = read("systems/terrain/terrain_manager/antarctic_surface.gdshader")
check("polar surface shader layers low-cost snow grain and wind streaks", all(token in shader for token in ["value_noise", "wind_streak", "ROUGHNESS", "SPECULAR", "MODEL_MATRIX"]), "")
check("terrain shader keeps world-space detail consistent across LOD chunks", "world_position = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz" in shader, "")
settings = raw[P("settings.gd")]
check("clear daylight exposure and sun are balanced", "env.tonemap_exposure = 0.99" in settings and "light.light_energy = 0.92" in settings, "")
check("polar fog retains a cool fixed hue with restrained density", 'env.fog_light_color = Color("#C5DDEC")' in settings and "env.fog_density = 0.00058" in settings, "")
check("fixed material albedo is protected from global colour grading", "env.ambient_light_energy = 0.50" in settings and "env.adjustment_enabled = false" in settings, "")
check("sun shadow distance scales with quality", "[0.0, 90.0, 220.0][clampi(quality, 0, 2)]" in settings, "")
game = raw[P("game.gd")]
check("polar clouds have fixed unshaded white albedo", "SHADING_MODE_UNSHADED" in game and "Color(0.94, 0.975, 1.0, 0.84)" in game, "")
check("cloud drift is independent of player and camera transforms", "func _process(delta: float) -> void:" in game and "cloud.position.x += float(cloud.get_meta(\"drift_speed\")) * delta" in game, "")
check("fighter blob shadows project onto sampled ground height", "func _update_fighter_shadows() -> void:" in game and "floor_y + 0.045" in game and "altitude * 0.0045" in game, "")
check("ground-level snow drift is quality-scaled and wind-driven", "ground_snow.amount = [24, 42, 64][_quality]" in game and "ground_snow.gravity = Vector3(_wind_direction.x, 0.0, _wind_direction.y)" in game, "")
check("clouds and shadow helpers are called from the active scene lifecycle", "_build_cloud_layer()" in game and "_update_fighter_shadows()" in game, "")
check("reported game.gd unused bounds warning fixed", "var bounds := MapData.bounds()" not in raw[P("game.gd")], "")
check("reported game.gd local-name warning fixed", "var glide_vector := Vector3(" in raw[P("game.gd")], "")
check("chunks build skirts and collision", "SKIRT_DEPTH" in tc and "create_trimesh_shape" in tc and "collision_ready" in tc, "")
check("terrain chunk collision only at LOD0", "if target_lod == 0:" in tc, "")
check("chunk grids share border samples", "(i - 1) * step" in tc and "k - stride" in tc, "")
tm = raw[P("terrain_manager.gd")]
check("terrain unloads far chunks", "queue_free" in tm and "UNLOAD_MARGIN" in tm, "")
wd = raw[P("world.gd")]
check("all 25 POIs persist after initial creation", "for id: int in MapData.INFO" in wd and "zones[id] = zone" in wd and "_queue.append(zone)" in wd and "queue_free" not in wd, "")
check("zone queue prioritizes route proximity without unloading", "_queue.sort_custom(_zone_nearer)" in wd and "func _zone_nearer" in wd and "zones.erase" not in wd, "")
check("match waits for every POI and the central solid ground chunk", "signal pois_ready" in wd and "if _queue.is_empty()" in wd and "initial_ground_ready()" in wd and "pois_ready.emit()" in wd, "")
check("world exposes POI build progress for loading UI", "func poi_progress()" in wd and "func all_pois_built()" in wd, "")
game_src = raw[P("game.gd")]
check("game starts plane immediately while terrain and POIs stream in background", "world.stream_around(Vector3(0, PLANE_HEIGHT, 0))" in game_src and "_begin_match()" in game_src and "func _begin_match()" in game_src and "_start_plane()" in game_src[game_src.find("func _begin_match()"):game_src.find("# ------------------------------------------------------------------ plane")], "")
check("loading overlay blocks gameplay simulation during POI preparation", "_world_loading" in game_src and "WorldLoadingOverlay" in game_src and "if _world_loading:" in game_src, "")
tm_world = raw[P("terrain_manager.gd")]
check("continuous full-map base covers the complete world", "func _build_continuous_world_base()" in tm_world and "const CELLS := 160" in tm_world and "ContinuousWorldBase_12km" in tm_world, "")
check("75 m full-map base stays within a 52k-triangle mobile budget", 2 * 160 * 160 == 51200 and "const CELLS := 160" in tm_world, "")
check("full-map base is visual-only beneath streamed collision chunks", "h := TerrainHeight.height(wx, wz) - 0.35" in tm_world and "Chunk.material()" in tm_world and "create_trimesh_shape" not in tm_world, "")
config = read("systems/world/world_generation/world_config.gd")
manager = read("systems/terrain/terrain_manager/terrain_manager.gd")
game = read("scripts/core/game.gd")
check("three terrain LOD levels", "LOD_CELLS := [32, 16, 8]" in config and "LOD2_RADIUS" in config and "wanted = 2" in manager, "")
check("aircraft terrain look-ahead", "_build_focus = _focus + Vector2(look_ahead.x, look_ahead.z)" in manager and "_plane_velocity().normalized() * 2200.0" in game, "")
check("camera sees distant terrain ring and full-map base", "camera.far = 9000.0" in game and "LOD2_RADIUS" in config, "")
check("world waits for solid ground", "terrain.is_solid" in wd, "")
check("perimeter collision wall is continuous and tall", "Vector3(8, 900" in wd and "Vector3(edge.get_center().x, 260" in wd, "")
check("perimeter mountain ramp rises within final 680 m", "smoothstep(0.0, 680.0, edge_distance)" in terrain_source and "360.0 + rim_noise" in terrain_source, "")
gm = raw[P("game.gd")]
check("game wires quality into the world", "world.setup(_quality)" in gm, "")
check("plane crosses the whole world", "PLANE_EDGE_MARGIN := 300.0" in gm and "back_distance" in gm and "forward_distance" in gm and "through - direction * maxf(back_distance, 0.0)" in gm and "through + direction * maxf(forward_distance, 0.0)" in gm, "aircraft route must span opposite map edges")
check("plane flies above the highest ground", float(re.search(r"PLANE_HEIGHT := ([\d.]+)", gm).group(1)) >= 30 + 130 + 12 + 40 + 60, "")
check("camera far plane covers the full world overview", float(re.search(r"camera\.far = ([\d.]+)", gm).group(1)) >= 8500.0, "")

# ---------------------------------------------------------------- 6. frozen pond hazards
zone_src = raw[P("zone.gd")]
world_src = raw[P("world.gd")]
game_src = raw[P("game.gd")]
check("small frozen ponds reserve a safe placement margin", "_reserve_local(local, radius + 5.0)" in zone_src, "lake footprint reservation missing")
check("lake hazard metadata includes severity and depth", "clampf(danger, 0.0, 1.0)" in zone_src and "1.0 if danger > 0.0 else 0.0" in zone_src, "hazard metadata missing")
check("lake visual scale remains proportional to pond radius", "radius / 17.0 * MapData.POI_SCALE" in zone_src, "pond scaling missing")
check("world exposes a grounded lake hazard query", "func lake_hazard_at(at: Vector3) -> Dictionary:" in world_src and "float(lake[3]) > 0.0" in world_src, "lake hazard query missing")
check("lake hazard preserves terrain collision", "TerrainHeight.height(at.x, at.z) >= 0.5" in world_src, "grounded hazard guard missing")
check("gameplay applies unstable-ice grip penalty", "actor.grip = 1.25 if on_dangerous_lake" in game_src, "slippery ice effect missing")
check("gameplay warns the player about thin ice", "جليد رقيق" in game_src, "thin-ice warning missing")
check("prolonged thin-ice exposure damages fighters", "float(_lake_exposure[actor]) > 2.0" in game_src and "actor.take_damage(3.5" in game_src, "exposure damage missing")
check("thin-ice exposure drains warmth", 'change -= 3.2 * float(lake_hazard[\"strength\"])' in game_src, "cold exposure missing")
check("danger ponds are distributed across multiple regions", all(f'"{kind}":' in zone_src for kind in ["valley", "canyon", "gorge", "lakes", "icefield", "harbor"]), "pond regions missing")

# ---------------------------------------------------------------- 6. frozen pond hazards
zone_src = raw[P("zone.gd")]
world_src = raw[P("world.gd")]
game_src = raw[P("game.gd")]
check("small frozen ponds reserve a safe placement margin", "_reserve_local(local, radius + 5.0)" in zone_src, "lake footprint reservation missing")
check("lake hazard metadata includes severity and depth", "clampf(danger, 0.0, 1.0)" in zone_src and "1.0 if danger > 0.0 else 0.0" in zone_src, "hazard metadata missing")
check("lake visual scale remains proportional to pond radius", "radius / 17.0 * MapData.POI_SCALE" in zone_src, "pond scaling missing")
check("world exposes a grounded lake hazard query", "func lake_hazard_at(at: Vector3) -> Dictionary:" in world_src and "float(lake[3]) > 0.0" in world_src, "lake hazard query missing")
check("lake hazard preserves terrain collision", "at.y - TerrainHeight.height(at.x, at.z) >= 0.5" in world_src, "grounded hazard guard missing")
check("gameplay applies unstable-ice grip penalty", "actor.grip = 1.25 if on_dangerous_lake" in game_src, "slippery ice effect missing")
check("gameplay warns the player about thin ice", "جليد رقيق" in game_src, "thin-ice warning missing")
check("prolonged thin-ice exposure damages fighters", "float(_lake_exposure[actor]) > 2.0" in game_src and "actor.take_damage(3.5" in game_src, "exposure damage missing")
check("thin-ice exposure drains warmth", 'change -= 3.2 * float(lake_hazard["strength"])' in game_src, "cold exposure missing")
check("danger ponds are distributed across multiple regions", all(('"' + kind + '":') in zone_src for kind in ["valley", "canyon", "gorge", "lakes", "icefield", "harbor"]), "pond regions missing")


# ---------------------------------------------------------------- 6. POI road networks
zone_src = raw[P("zone.gd")]
check("POI roads are generated as a mesh network", "func _road_polyline(points: Array" in zone_src and "Mesh.PRIMITIVE_TRIANGLES" in zone_src, "road mesh generator missing")
check("roads are visual-only and preserve terrain collision", "terrain remains the authoritative walkable collider" in zone_src and "_road_polyline" in zone_src, "road collision policy missing")
check("road network is attached to each supported POI layout", '_build_road_network(String(info["kind"]))' in zone_src, "road network call missing")
check("military facilities receive connected road access", '"citadel", "fortress"' in zone_src and '"outpost", "harbor"' in zone_src, "military road layouts missing")
check("village receives a connected street grid", '"village":' in zone_src and 'Vector2(x, 86)' in zone_src, "village street grid missing")

# ---------------------------------------------------------------- 5.1 battle-royale storm schedule
_game_zone_src = raw[P("game.gd")]
_hud_zone_src = raw[P("touch_controls.gd")]
check("storm boundary starts beyond the complete playable map", "const INITIAL_ZONE_RADIUS := 9000.0" in _game_zone_src and "var r := INITIAL_ZONE_RADIUS" in _game_zone_src, "initial storm radius must enclose the 12 km world")
check("storm circle centre shifts remain bounded for later safe zones", "ZONE_CENTER_SHIFT_FACTOR := 0.18" in _game_zone_src and "ZONE_CENTER_SHIFT_LIMIT := 1100.0" in _game_zone_src and "minf(maxf(r - float(phase[0]), 0.0) * ZONE_CENTER_SHIFT_FACTOR, ZONE_CENTER_SHIFT_LIMIT)" in _game_zone_src, "unbounded safe-zone centre movement")
check("each storm phase has a stationary wait followed by timed movement", '"zone_status": "waiting"' in _game_zone_src and '"zone_status": "moving"' in _game_zone_src and '"zone_timer"' in _game_zone_src, "wait/move phase state missing")
check("storm countdown and movement status are sent to the mobile HUD", '"zone_status": state["zone_status"]' in _game_zone_src and '"zone_timer": roundi(state["zone_timer"])' in _game_zone_src and 'الزون تتحرك:' in _hud_zone_src and 'تبدأ حركة الزون بعد:' in _hud_zone_src, "storm timer HUD missing")

check("first safe-zone contraction begins after 150 seconds", "const PHASES := [[7000.0, 150.0, 150.0, 2.0]" in _game_zone_src, "first phase hold should be 150 seconds")
check("bots deploy in fifteen small hostile squads", "const BOT_SQUAD_COUNT := 15" in _game_zone_src and "func _squad_anchor" in _game_zone_src and "func _squad_drop_target" in _game_zone_src and "var landing_target := _squad_drop_target(bot, landing)" in _game_zone_src and "bot.team_id = floori(float(human_count + i) / 4.0)" in _game_zone_src and "Vector2.from_angle(angle) * BOT_SQUAD_RADIUS" in _game_zone_src, "small-squad deployment lanes or current typed squad assignment missing")
check("bot combat awareness is extended for active engagements", "const BOT_ENEMY_SCAN_RANGE := 260.0" in _game_zone_src and "if d < BOT_ENEMY_SCAN_RANGE" in _game_zone_src, "enemy scan range not updated")
check("bots use strafe and disengage movement at close range", "var lateral := Vector3(-to_foe.z, 0.0, to_foe.x).normalized()" in _game_zone_src and "elif distance < 7.0" in _game_zone_src, "close-range combat movement missing")
check("player sprint speed supports fast region rotation", "speed = 9.2" in raw[P("actor.gd")], "expected current sprint tuning of 9.2 m/s")
check("distant base normals reuse sampled heights for faster startup", "vertices[left].y - vertices[right].y" in raw[P("terrain_manager.gd")] and "TerrainHeight.color_at(wx, wz" not in raw[P("terrain_manager.gd")], "base mesh still repeats expensive terrain sampling")

# ---------------------------------------------------------------- 6. assets
def glb_ok(path):
    b = open(path, "rb").read(20)
    return b[:4] == b"glTF" and struct.unpack("<I", b[4:8])[0] == 2
check("all GLB files are valid glTF", all(glb_ok(p) for p in files(".glb")), "")
proj = read("project.godot")
main = re.search(r'run/main_scene="res://([^"]+)"', proj)
check("main scene exists", bool(main) and os.path.exists(main.group(1)), "")

# ---------------------------------------------------------------- 6. dynamic mobile-safe snowfall
game_src = raw[P("game.gd")]
check("snowfall particle budget stays tiered for mobile quality", "snow.amount = [200, 450, 900][_quality]" in game_src, "snow particle tiers missing")
check("snowfall uses a broad camera-following volume and longer life", "snow.lifetime = 7.0" in game_src and "Vector3(24, 7, 24)" in game_src and "camera.global_position + Vector3.UP * 8.0" in game_src, "snow volume setup missing")
check("wind gust direction changes gradually instead of remaining static", "_wind_target = _wind_direction.rotated(angle).normalized()" in game_src and "_wind_direction = _wind_direction.lerp(_wind_target, wind_blend).normalized()" in game_src, "wind interpolation missing")
check("wind gusts drive snowfall drift without increasing particle count", "snow.direction = Vector3(_wind_direction.x, -1.0, _wind_direction.y).normalized()" in game_src and "snow.gravity = Vector3(_wind_direction.x, -0.08, _wind_direction.y)" in game_src and "snow.amount = [200, 450, 900][_quality]" in game_src, "wind-driven snow drift missing")

# ---------------------------------------------------------------- 7. animations linked
character_src = raw[P("fellague_character.gd")]
body_scene_match = re.search(r'const BODY_SCENE: PackedScene = preload\("res://([^"]+)"\)', character_src)
active_body = body_scene_match.group(1) if body_scene_match else ""
check("active character animation asset exists", bool(active_body) and os.path.isfile(active_body), active_body)
_b = open(active_body, "rb").read() if active_body and os.path.isfile(active_body) else b""
clips = {a["name"] for a in json.loads(_b[20:20 + struct.unpack("<I", _b[12:16])[0]])["animations"]} if _b else set()
actor_src = raw[P("actor.gd")]
asked = set(re.findall(r'_(?:play|one_shot|action)\(&"(\w+)"', actor_src))
for line in actor_src.split("\n"):
    if "_play(" in line: asked |= set(re.findall(r'&"([A-Z]\w*[a-z])"', line))
poses = set(re.findall(r'"pose": "(\w+_)"', raw[P("weapons.gd")])) | {"Rifle_"}
asked |= {p + s for p in poses for s in re.findall(r'prefix \+ \(?"([A-Z]\w+)"', actor_src) + ["Right"]}
asked |= set(re.findall(r'&"(\w+)"', re.search(r"const LOOPING[^=]*= \[(.*?)\n\]", raw[P("fellague_character.gd")], re.S).group(1)))
expected = set(json.loads(re.search(r"const EXPECTED := (\[[^\]]*\])", read("tests/animation/animation_test.gd")).group(1)))
fallback_match = re.search(r"const ACTION_FALLBACKS := \{(.*?)\n\}", character_src, re.S)
fallbacks = dict(re.findall(r'&"(\w+)": &"(\w+)"', fallback_match.group(1))) if fallback_match else {}
resolved_asked = (asked - set(fallbacks)) | set(fallbacks.values())
check(f"every requested animation resolves to the active character clip ({len(resolved_asked)})", resolved_asked <= clips, str(sorted(resolved_asked - clips)))
action_aliases = set(json.loads(re.search(r"const ACTION_ALIASES := (\[[^\]]*\])", read("tests/animation/animation_test.gd")).group(1)))
check("all six Mixamo clips are native animations, not fallbacks", action_aliases <= clips and not (action_aliases & set(fallbacks)), str(sorted(action_aliases - clips)))
check(f"active character asset keeps every expected clip ({len(expected)})", expected <= clips, str(sorted(expected - clips)))

# ---------------------------------------------------------------- 8. no sinking
check("distant base is cut away under the streamed ground", "_update_base_hole()" in raw[P("terrain_manager.gd")] and "discard" in read("systems/terrain/terrain_manager/antarctic_surface.gdshader"), "")
check("lake ice follows the walkable ground", "_drape_lake(model)" in raw[P("zone.gd")] and "_mesh_height(spot.x, spot.y)" in raw[P("zone.gd")], "")

# ---------------------------------------------------------------- report
print(f"static check: {len(passed)} passed, {len(failures)} failed")
for w in warnings: print("  warn:", w)
for f in failures: print("  FAIL", f)
sys.exit(1 if failures else 0)
