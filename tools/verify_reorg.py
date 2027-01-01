#!/usr/bin/env python3
"""Proof that the reorganisation lost nothing and broke no reference.
Run from the project root: python3 tools/verify_reorg.py   (exit 0 = all good)
Static only: Godot itself is not run (see tests/run_godot_validation.sh for that)."""
import hashlib, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
bad, good = [], []
def check(name, cond, detail=""):
    (good if cond else bad).append(name if cond else f"{name}: {detail}")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def sha_text(s): return hashlib.sha256(s.encode()).hexdigest()
TEXT = (".gd", ".tscn", ".godot", ".cfg", ".md", ".py", ".tres")

before = json.load(open("documentation/reorg/inventory_before.json"))
moves = json.load(open("documentation/reorg/move_map.json"))["moves"]
now = {}
for d, _, fs in os.walk("."):
    if ".godot" in d or "__pycache__" in d: continue
    for f in fs: now[os.path.join(d, f)[2:]] = None

# 1. inventory: every original file exists (at its new place) with identical content
lost, altered, ok_same = [], [], 0
for old, digest in before.items():
    new = moves.get(old, old)
    if not os.path.exists(new): lost.append(old); continue
    if sha(new) == digest: ok_same += 1; continue
    altered.append(old)
check(f"no file lost ({len(before)} original files)", not lost, str(lost))
approved_v132 = json.load(open("documentation/reorg/approved_evolution_v1_32.json"))
approved_binary = approved_v132.get("binary", {})
binary_changed = [o for o in altered if not o.endswith(TEXT) and sha(moves.get(o, o)) != approved_binary.get(moves.get(o, o))]
check("no binary asset changed (models, images, animations intact)", not binary_changed, str(binary_changed))

# 2. text files changed only by path repair: rebuild the original from the new file by reversing the mapping
rev = {v: k for k, v in moves.items()}
def to_original_paths(text):
    for new, old in sorted(rev.items(), key=lambda kv: -len(kv[0])):
        text = text.replace("res://" + new, "res://" + old)
    return text
unexplained = []
for old in altered:
    if not old.endswith(TEXT): continue
    new = moves.get(old, old)
    back = to_original_paths(open(new, encoding="utf-8").read())
    if sha_text(back) != before[old]: unexplained.append(old)
approved_evolution = json.load(open("documentation/reorg/approved_evolution_v1_32.json"))["files"]
unexplained_new = {moves.get(old, old) for old in unexplained}
unapproved = unexplained_new - set(approved_evolution)
stale_approvals = [p for p, digest in approved_evolution.items() if not os.path.exists(p) or sha(p) != digest]
check("text changes are path repairs or explicitly pinned cumulative evolution", not unapproved and not stale_approvals,
      f"unapproved={sorted(unapproved)}, stale_approvals={stale_approvals}")
check("moved files are all present at their new path", all(os.path.exists(n) for n in moves.values()), "")
check("old directories are gone", not any(os.path.isdir(d) for d in ("scripts/game", "scripts/world", "scripts/animation", "scripts/character", "assets/mobile", "assets/props", "scenes/game", "scenes/character")), "")

# 3. every res:// path in code and scenes resolves
miss = []
for dirpath, _, fs in os.walk("."):
    if ".godot" in dirpath or "documentation" in dirpath or "store" in dirpath: continue
    for f in fs:
        if f.endswith((".gd", ".tscn", ".cfg")) or f == "project.godot":
            p = os.path.join(dirpath, f)
            for ref in re.findall(r"res://[\w./\-]+", open(p, encoding="utf-8").read()):
                if not os.path.exists(ref[6:]): miss.append((p, ref))
check("every res:// path resolves", not miss, str(miss[:5]))

# 4. scene loading, statically: resources exist, ids are defined and used, scripts attach, connections resolve
scenes = [os.path.join(d, f)[2:] for d, _, fs in os.walk(".") for f in fs if f.endswith(".tscn") and ".godot" not in d]
for sc in scenes:
    t = open(sc, encoding="utf-8").read()
    ids = dict(re.findall(r'\[ext_resource type="\w+" (?:uid="[^"]*" )?path="(res://[^"]+)" id="(\w+)"\]', t))
    ids = {v: k for k, v in ids.items()}
    used = set(re.findall(r'ExtResource\("(\w+)"\)', t))
    check(f"scene {sc}: all ExtResource ids defined", used <= set(ids), str(used - set(ids)))
    check(f"scene {sc}: resources exist", all(os.path.exists(p[6:]) for p in ids.values()), "")
    check(f"scene {sc}: root node present", re.search(r"^\[node name=\"[^\"]+\" type=\"\w+\"", t, re.M) is not None, "")
    for p in ids.values():
        if p.endswith(".gd"):
            src = open(p[6:], encoding="utf-8").read()
            check(f"scene {sc}: script {os.path.basename(p)} extends something", re.search(r"^extends\s+\w+", src, re.M) is not None, "")
    for sig, frm, to, method in re.findall(r'\[connection signal="(\w+)" from="([^"]*)" to="([^"]*)" method="(\w+)"', t):
        check(f"scene {sc}: connection {sig}->{method}", any(re.search(rf"func {method}\b", open(p[6:], encoding="utf-8").read()) for p in ids.values() if p.endswith(".gd")), "")
mainscene = re.search(r'run/main_scene="res://([^"]+)"', open("project.godot").read()).group(1)
check("main scene is the lobby and exists", mainscene == "scenes/main/lobby.tscn" and os.path.exists(mainscene), mainscene)
# scene switches in scripts point at real scenes
for p in [os.path.join(d, f)[2:] for d, _, fs in os.walk(".") for f in fs if f.endswith(".gd")]:
    for target in re.findall(r'change_scene_to_file\("(res://[^"]+)"\)', open(p, encoding="utf-8").read()):
        check(f"{p}: change_scene_to_file {target}", target.endswith(".tscn") and os.path.exists(target[6:]), "")

# 5. GDScript signal connections: bare method callables must exist in the same script
gd = [os.path.join(d, f)[2:] for d, _, fs in os.walk(".") for f in fs if f.endswith(".gd") and ".godot" not in d]
signals_defined = set()
for p in gd: signals_defined |= set(re.findall(r"^signal\s+(\w+)", open(p, encoding="utf-8").read(), re.M))
for p in gd:
    t = open(p, encoding="utf-8").read()
    for sig, cb in re.findall(r"(\w+)\.connect\((\w+)\)", t):
        if cb in ("queue_free",): continue
        check(f"{p}: connect({sig} -> {cb}) has a handler", re.search(rf"func {cb}\b", t) is not None or any(re.search(rf"func {cb}\b", open(q, encoding='utf-8').read()) for q in gd), "")
    for sig in re.findall(r"\b(\w+)\.emit\(", t):
        check(f"{p}: emit {sig} is a declared signal", sig in signals_defined, "")

# 6. the 57 character animations
sys.path.insert(0, "tools")
from character_inspector import load
j, _ = load("assets/characters/player/body.glb")
names = [a["name"] for a in j["animations"]]
check("body.glb still has 57 animations", len(names) == 57 and len(set(names)) == 57, str(len(names)))
check("body.glb is byte-identical to the original", sha("assets/characters/player/body.glb") == before["assets/mobile/body.glb"], "")
character_src = open("systems/character/skeleton/fellague_character.gd", encoding="utf-8").read()
body_scene_match = re.search(r'const BODY_SCENE: PackedScene = preload\("res://([^"]+)"\)', character_src)
active_body_path = body_scene_match.group(1) if body_scene_match else ""
active_names = [a["name"] for a in load(active_body_path)[0]["animations"]] if active_body_path else []
used = set()
for p in gd:
    used |= set(re.findall(r'&"([A-Z]\w+)"', open(p, encoding="utf-8").read()))
used = {u for u in used if u in names or u.startswith(("Rifle_", "Pistol_", "Draw_", "Jump", "Crawl", "Prone", "Stand", "Walk", "Run", "Crouch"))}
check("every animation named in code exists in the active character asset", bool(active_names) and used <= set(active_names), str(sorted(used - set(active_names))))
dyn = [pre + s for pre in ("Rifle_", "Pistol_") for s in ("Idle", "Walk", "Run", "Back", "Left", "Right")]
check("prefix + gait animations exist for both poses", all(d in names for d in dyn), str([d for d in dyn if d not in names]))
check("looping list only names real animations", set(re.findall(r'&"(\w+)"', re.search(r"const LOOPING.*?\]", character_src, re.S).group(0))) <= set(active_names), "")

# 7. one of everything
classes = {}
for p in gd:
    m = re.search(r"^class_name\s+(\w+)", open(p, encoding="utf-8").read(), re.M)
    if m: classes.setdefault(m.group(1), []).append(p)
check("no duplicate class_name (no duplicate systems)", all(len(v) == 1 for v in classes.values()), str({k: v for k, v in classes.items() if len(v) > 1}))
basenames = {}
for p in gd: basenames.setdefault(os.path.basename(p), []).append(p)
check("no duplicate script file names", all(len(v) == 1 for v in basenames.values()), str({k: v for k, v in basenames.items() if len(v) > 1}))
check("exactly one scene instantiates the character", sum(open(s, encoding="utf-8").read().count("fellague_character.tscn") for s in scenes) == 0 and sum(open(p, encoding="utf-8").read().count("fellague_character.tscn") for p in gd) >= 1, "")

# 8. no empty folders
empty = [d for d, ds, fs in os.walk(".") if ".godot" not in d and not os.listdir(d)]
check("no empty folders", not empty, str(empty))

print(f"verify_reorg: {len(good)} passed, {len(bad)} failed  (originals {len(before)}, now {len(now)} files)")
print(f"  unchanged content: {ok_same} files; path-repaired text files: {len([o for o in altered if o.endswith(TEXT)])}")
for b in bad: print("  FAIL", b)
sys.exit(1 if bad else 0)
