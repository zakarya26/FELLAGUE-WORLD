#!/usr/bin/env python3
"""Regenerates the machine-derived documents in documentation/ from the real project files.
Run from the project root: python3 tools/gen_docs.py"""
import json, os, re, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, "tools")
from character_inspector import load, acc
import numpy as np

def all_files():
    out = []
    for d, ds, fs in os.walk("."):
        ds[:] = sorted(x for x in ds if x not in (".godot", "__pycache__"))
        out += [os.path.join(d, f)[2:] for f in sorted(fs)]
    return sorted(out)
FILES = all_files()
GD = [f for f in FILES if f.endswith(".gd")]
TSCN = [f for f in FILES if f.endswith(".tscn")]
GLB = [f for f in FILES if f.endswith(".glb")]
def strip(src):
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "#":
            while i < n and src[i] != "\n": i += 1
        elif c in "\"'":
            q = c; i += 1
            while i < n and src[i] != q:
                if src[i] == "\\": i += 1
                i += 1
            i += 1
        else: out.append(c); i += 1
    return "".join(out)
RAW = {f: open(f, encoding="utf-8").read() for f in GD}
CODE = {f: strip(RAW[f]) for f in GD}

def module(path):
    p = path.split("/")
    if p[0] == "systems": return "/".join(p[:3]) if len(p) > 3 else "/".join(p[:2])
    if p[0] == "scripts": return "/".join(p[:2])
    if p[0] == "scenes": return "scenes/" + p[1]
    if p[0] == "assets": return "assets/" + "/".join(p[1:3]) if len(p) > 3 else "assets/" + p[1]
    return p[0]

# ------------------------------------------------------------------ COMPLETE_PROJECT_TREE
def tree_md():
    lines = ["# COMPLETE PROJECT TREE", "", "Every actual directory and file (generated from disk by `tools/gen_docs.py`, not a proposal).", "", "```", "FELLAGUE_WORLD/"]
    def walk(d, prefix):
        entries = sorted(os.listdir(d or "."), key=lambda e: (os.path.isfile(os.path.join(d or ".", e)), e.lower()))
        entries = [e for e in entries if e not in (".godot", "__pycache__")]
        for i, e in enumerate(entries):
            last = i == len(entries) - 1
            full = os.path.join(d, e) if d else e
            if os.path.isdir(full):
                lines.append(f"{prefix}{'└── ' if last else '├── '}{e}/")
                walk(full, prefix + ("    " if last else "│   "))
            else:
                kb = os.path.getsize(full) / 1024
                size = f"{kb:.0f} KB" if kb >= 1 else f"{os.path.getsize(full)} B"
                lines.append(f"{prefix}{'└── ' if last else '├── '}{e}  ({size})")
    walk("", "")
    lines += ["```", "", f"{len([f for f in FILES])} files in {len({os.path.dirname(f) for f in FILES})} directories. No directory is empty."]
    return "\n".join(lines) + "\n"

# ------------------------------------------------------------------ SCRIPT_REGISTRY
def script_registry():
    rows = ["# SCRIPT REGISTRY", "", "Generated from the scripts. `class_name` scripts are global; the others are loaded with `preload`.", "",
            "| Script | Module | class_name | extends | Lines | Functions | Signals | Preloads |", "|---|---|---|---|---|---|---|---|"]
    for f in GD:
        t = RAW[f]; c = CODE[f]
        cn = (re.search(r"^class_name\s+(\w+)", t, re.M) or [None, "-"])[1]
        ex = (re.search(r"^extends\s+(\w+)", t, re.M) or [None, "-"])[1]
        funcs = len(re.findall(r"^\s*(?:static\s+)?func\s", c, re.M))
        sigs = ", ".join(re.findall(r"^signal\s+(\w+)", c, re.M)) or "-"
        pre = ", ".join(sorted({os.path.basename(p) for p in re.findall(r'preload\("res://([^"]+)"\)', t)})) or "-"
        rows.append(f"| `{f}` | {module(f)} | {cn} | {ex} | {t.count(chr(10)) + 1} | {funcs} | {sigs} | {pre} |")
    return "\n".join(rows) + "\n"

# ------------------------------------------------------------------ ASSET_REGISTRY
def asset_registry():
    users = {g: sorted({f for f in GD + TSCN if "res://" + g in open(f, encoding="utf-8").read()}) for g in GLB}
    rows = ["# ASSET REGISTRY", "", "Every model in `assets/`, read from the files themselves.", "",
            "| Model | Size | Meshes | Triangles | Skinned | Animations | Used by |", "|---|---|---|---|---|---|---|"]
    for g in GLB:
        j, bn = load(g)
        tris = sum(j["accessors"][pr["indices"]]["count"] // 3 for m in j["meshes"] for pr in m["primitives"] if "indices" in pr)
        rows.append(f"| `{g}` | {os.path.getsize(g) / 1024:.0f} KB | {len(j['meshes'])} | {tris} | {'yes' if j.get('skins') else 'no'} | {len(j.get('animations', []))} | " + (", ".join(f"`{os.path.basename(u)}`" for u in users[g]) or "*(no code reference: kept, see notes)*") + " |")
    other = [f for f in FILES if f.endswith((".png", ".svg"))]
    rows += ["", "Other binary assets: " + ", ".join(f"`{o}`" for o in other) + ".", "",
             "Notes: `assets/environment/terrain/polar_terrain.glb` is the old hand-made peaks backdrop; it is still shown behind the lobby. In-match ground is generated by the continuous terrain system. Four detailed multi-material Antarctic facility GLBs provide the research hangar, barracks, radar station, and cryogenic fuel depot. A multi-peak serac GLB adds natural glacial formations to suitable ice terrain. The 57 original character animations live inside `assets/characters/player/body.glb`; the active `body.retargeted.glb` preserves that rig and adds six retargeted Mixamo clips.",
             "", "## Character animations (57, unchanged)", ""]
    j, _ = load("assets/characters/player/body.glb")
    rows.append(", ".join(f"`{a['name']}`" for a in j["animations"]))
    return "\n".join(rows) + "\n"

# ------------------------------------------------------------------ SCENE_HIERARCHY
def scene_hierarchy():
    out = ["# SCENE HIERARCHY", "", "## Scene files (parsed from `.tscn`)", ""]
    for sc in TSCN:
        t = open(sc, encoding="utf-8").read()
        res = dict((i, p) for p, i in re.findall(r'\[ext_resource [^\]]*?path="(res://[^"]+)" id="(\w+)"\]', t))
        out += [f"### `{sc}`", "```"]
        for m in re.finditer(r'^\[node name="([^"]+)" type="(\w+)"(?: parent="([^"]*)")?[^\]]*\]\n((?:(?!\[).*\n?)*)', t, re.M):
            name, typ, parent, body = m.groups()
            depth = 0 if parent is None else (1 if parent == "." else parent.count("/") + 2)
            s = re.search(r'script = ExtResource\("(\w+)"\)', body)
            out.append("  " * depth + f"{name} ({typ})" + (f"  <- {res[s.group(1)][6:]}" if s else ""))
        out += ["```", ""]
    out += ["## Runtime hierarchy (built by `scripts/core/game.gd`; there is only one of each)", "```",
            "Arantika (Node3D)                      scenes/world/arantika.tscn + scripts/core/game.gd",
            "├── World                              systems/world/world_manager/world.gd",
            "│   ├── Terrain (TerrainManager)       systems/terrain/terrain_manager/terrain_manager.gd",
            "│   │   └── Chunk_x_z (up to ~130)     terrain_chunk.gd: MeshInstance3D + StaticBody3D + Features",
            "│   ├── Zone_n (persistent x25)         systems/world/world_zones/zone.gd: POI facilities, props, doors, loot",
            "│   └── edge walls (4 StaticBody3D)",
            "├── Player (Actor)                     systems/character/player/actor.gd, one instance",
            "│   └── body: CharacterBody3D          scenes/characters/player/fellague_character.tscn",
            "│       └── Skeleton3D + 15 body modules + head + garments (57 animations in AnimationPlayer)",
            "├── Bots (Actor) x59                   same Actor class, same character scene",
            "├── Camera rig (SpringArm3D + Camera3D)",
            "├── Sun, WorldEnvironment, snow CPUParticles3D, safe-zone ring",
            "├── World-loading overlay and POI/ground readiness gate",
            "└── HUD (CanvasLayer)  TouchControls   systems/controls/mobile/touch_controls.gd",
            "```", "",
            "Lobby: `scenes/main/lobby.tscn` + `systems/ui/lobby.gd` (main scene). It starts a match with `change_scene_to_file(scenes/world/arantika.tscn)`."]
    return "\n".join(out) + "\n"

# ------------------------------------------------------------------ SYSTEM_DEPENDENCIES
def dependencies():
    classes = {}
    for f in GD:
        m = re.search(r"^class_name\s+(\w+)", RAW[f], re.M)
        if m: classes[m.group(1)] = f
    sig_owner = {}
    for f in GD:
        for s in re.findall(r"^signal\s+(\w+)", CODE[f], re.M): sig_owner.setdefault(s, []).append(f)
    edges = {}
    def add(a, b, kind, why):
        if a != b: edges.setdefault((a, b), {}).setdefault(kind, set()).add(why)
    for f in GD:
        for p in re.findall(r'(?:preload|load)\("res://([^"]+)"\)', RAW[f]):
            kind = "asset" if p.endswith(".glb") else "scene" if p.endswith(".tscn") else "preload"
            add(module(f), module(p), kind, os.path.basename(p))
        for p in re.findall(r'change_scene_to_file\("res://([^"]+)"\)', RAW[f]): add(module(f), module(p), "scene switch", os.path.basename(p))
        for cn, cf in classes.items():
            if cf != f and re.search(rf"\b{cn}\b", CODE[f]): add(module(f), module(cf), "class", cn)
        for s in re.findall(r"\.(\w+)\.connect\(", CODE[f]):
            for owner in sig_owner.get(s, []): add(module(f), module(owner), "signal", s)
    for sc in TSCN:
        for p in re.findall(r'path="res://([^"]+\.gd)"', open(sc, encoding="utf-8").read()): add(module(sc), module(p), "script", os.path.basename(p))
    mods = sorted({m for e in edges for m in e})
    out = ["# SYSTEM DEPENDENCIES", "",
           "Generated from `preload`, `class_name` use, scene switches, signal connections and scene scripts. `A -> B` means *A uses B*.", "",
           "## Dependency list", "", "| From | To | How |", "|---|---|---|"]
    for (a, b), kinds in sorted(edges.items()):
        how = "; ".join(f"{k}: {', '.join(sorted(v))}" for k, v in sorted(kinds.items()))
        out.append(f"| `{a}` | `{b}` | {how} |")
    out += ["", "## Graph", "", "```mermaid", "flowchart LR"]
    ident = lambda m: re.sub(r"\W", "_", m)
    for m in mods: out.append(f'  {ident(m)}["{m}"]')
    for (a, b), kinds in sorted(edges.items()):
        out.append(f"  {ident(a)} -->|{'/'.join(sorted(kinds))}| {ident(b)}")
    out += ["```", ""]
    # cycles among systems/ modules (assets and scenes are leaves)
    graph = {}
    for (a, b) in edges:
        if a.startswith(("systems", "scripts")) and b.startswith(("systems", "scripts")): graph.setdefault(a, set()).add(b)
    cycles = []
    def dfs(node, path, seen):
        for nxt in sorted(graph.get(node, ())):
            if nxt in path: cycles.append(path[path.index(nxt):] + [nxt])
            elif nxt not in seen:
                seen.add(nxt); dfs(nxt, path + [nxt], seen)
    for n in sorted(graph): dfs(n, [n], {n})
    uniq = {tuple(sorted(set(c))) for c in cycles}
    out += ["## Coupling review", ""]
    out.append("Dependency cycles between code modules: " + ("none." if not uniq else "; ".join(" <-> ".join(c) for c in sorted(uniq)) + "."))
    fan_in = {}
    for (a, b) in edges:
        if b.startswith("systems"): fan_in.setdefault(b, set()).add(a)
    out += ["", "Most depended-on modules: " + ", ".join(f"`{m}` ({len(v)})" for m, v in sorted(fan_in.items(), key=lambda kv: -len(kv[1]))[:5]) + ".",
            "", "Known tight spots (documented, not hidden):",
            "- `scripts/core/game.gd` is the orchestrator: match flow, safe zone, bots, weather, camera and HUD data all live in it. It depends on every system on purpose; no system depends on it.",
            "- `systems/character/player/actor.gd` bundles movement, stance, combat, inventory and weapon placement in one class. Splitting it is future work (see PROJECT_ARCHITECTURE.md).",
            "- `systems/controls/mobile/touch_controls.gd` draws both the controls and the HUD.",
            "- `systems/optimization/settings.gd` holds player options and also builds the sky/environment."]
    return "\n".join(out) + "\n", edges, uniq

docs = {
    "COMPLETE_PROJECT_TREE.md": tree_md(),
    "SCRIPT_REGISTRY.md": script_registry(),
    "ASSET_REGISTRY.md": asset_registry(),
    "SCENE_HIERARCHY.md": scene_hierarchy(),
}
dep_md, edges, cycles = dependencies()
docs["SYSTEM_DEPENDENCIES.md"] = dep_md
os.makedirs("documentation", exist_ok=True)
for name, text in docs.items():
    open(f"documentation/{name}", "w", encoding="utf-8").write(text)
print("generated:", ", ".join(docs), "| module edges:", len(edges), "| cycles:", len(cycles))
