#!/usr/bin/env python3
"""Convert the supplied Sig P228 FBX into assets/weapons/pistol.glb.

Conventions of the game's weapon models: barrel along +Z, up = +Y, metres.
The FBX hierarchy already satisfies this after its own node transforms are applied,
so only a uniform scale (to a real 195 mm length) and a translation (grip centre onto
the existing GRIP point (0, -0.05, -0.035)) are needed. Rig/animation nodes are dropped
(the game animates the character, not the gun)."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import fbx_to_glb as F

SRC = sys.argv[1]
DST = sys.argv[2] if len(sys.argv) > 2 else "assets/weapons/pistol.glb"
LENGTH = 0.195
GRIP_TARGET = np.array([0.0, -0.05, -0.035])
GRIP_SRC = np.array([0.0, -18.0, -28.0])   # centre of the grip/magazine well in FBX world units

roots, ver = F.parse(SRC)
objs = [r for r in roots if r[0] == "Objects"][0]
conn = F.find([r for r in roots if r[0] == "Connections"][0], "C")
models = {}
for m in F.find(objs, "Model"):
    pr = {p[1][0]: np.array([float(x) for x in p[1][4:7]]) for p in F.find(m, "Properties70")[0][2]
          if p[1][0] in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
    models[int(m[1][0])] = dict(name=m[1][1].split("\x00")[0], T=pr.get("Lcl Translation", np.zeros(3)),
                                R=pr.get("Lcl Rotation", np.zeros(3)), S=pr.get("Lcl Scaling", np.ones(3)))
geos = {int(g[1][0]): g for g in F.find(objs, "Geometry")}
mats = {int(g[1][0]): g[1][1].split("\x00")[0] for g in F.find(objs, "Material")}
parent, geo_of, mats_of = {}, {}, {}
for c in conn:
    a, b = int(c[1][1]), int(c[1][2])
    if a in models and b in models: parent[a] = b
    if a in geos and b in models: geo_of[b] = a
    if a in mats and b in models: mats_of.setdefault(b, []).append(a)

def rot(e):
    x, y, z = np.radians(e)
    Rx = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    Ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Rz = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx

def world(mid):
    m = models[mid]; M = np.eye(4); M[:3, :3] = rot(m["R"]) @ np.diag(m["S"]); M[:3, 3] = m["T"]
    return world(parent[mid]) @ M if mid in parent else M

pieces = []
for mid, gid in geo_of.items():
    pos, nrm, uv, mat_i = F.extract(geos[gid])
    W = world(mid)
    P = (W[:3, :3] @ pos.T).T + W[:3, 3]
    N = (np.linalg.inv(W[:3, :3]).T @ nrm.T).T if nrm is not None else None
    names = [mats[x] for x in mats_of.get(mid, [])] or ["mid_metal"]
    for t in range(len(P) // 3):
        pieces.append((P[t*3:t*3+3], None if N is None else N[t*3:t*3+3], names[min(int(mat_i[t]), len(names)-1)]))

allp = np.concatenate([p[0] for p in pieces])
s = LENGTH / (allp[:, 2].max() - allp[:, 2].min())
shift = GRIP_TARGET - GRIP_SRC * s
order = ["mid_metal", "dark_metal", "soft_metal"]
prims = []; tris_total = 0
for mi, name in enumerate(order):
    sel = [p for p in pieces if p[2] == name]
    if not sel: continue
    pos = (np.concatenate([p[0] for p in sel]) * s + shift).astype(np.float32)
    nrm = np.concatenate([p[1] for p in sel]).astype(np.float32) if sel[0][1] is not None else F.recompute_normals(pos)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    # winding sanity: geometric normal should agree with the authored normal
    tri = pos.reshape(-1, 3, 3); g = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    agree = float(np.mean(np.sum(g * nrm.reshape(-1, 3, 3).mean(1), axis=1) > 0))
    print(f"{name}: {len(pos)//3} tris, winding agrees {agree:.1%}")
    if agree < 0.5:  # mirrored hierarchy: flip winding
        pos = pos.reshape(-1, 3, 3)[:, [0, 2, 1]].reshape(-1, 3); nrm = nrm.reshape(-1, 3, 3)[:, [0, 2, 1]].reshape(-1, 3)
    tris_total += len(pos) // 3
    prims.append((pos, nrm, None, mi))

F.build_glb(prims, DST, "pistol")
# Readable steel colours (the FBX diffuse values are near-black, which vanishes in snow light).
import json, struct
d = bytearray(open(DST, "rb").read())
L = struct.unpack_from("<I", d, 12)[0]; js = json.loads(bytes(d[20:20+L]))
pal = {0: ([0.11, 0.115, 0.125, 1], 0.92, 0.34), 1: ([0.045, 0.047, 0.052, 1], 0.80, 0.52), 2: ([0.30, 0.31, 0.33, 1], 0.95, 0.30)}
for i, mt in enumerate(js["materials"]):
    c, me, ro = pal[i]; mt["pbrMetallicRoughness"] = {"baseColorFactor": c, "metallicFactor": me, "roughnessFactor": ro}
j = json.dumps(js, separators=(",", ":")).encode()
while len(j) % 4: j += b" "
rest = bytes(d[20+L:])
total = 12 + 8 + len(j) + len(rest)
open(DST, "wb").write(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j + rest)
a = np.concatenate([p[0] for p in prims])
print("triangles", tris_total, "bbox", a.min(0).round(3), a.max(0).round(3), "bytes", os.path.getsize(DST))
