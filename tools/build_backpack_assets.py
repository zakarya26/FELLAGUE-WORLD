#!/usr/bin/env python3
"""Procedural rounded backpacks (no box primitives) -> assets/equipment/backpack_small.glb / backpack_large.glb.
Convention: y up, +Z = the outward (back-facing) side with pockets, -Z = the side against the wearer's back."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import fbx_to_glb as F

def sgn_pow(v, e):
    return np.sign(v) * np.abs(v) ** e

def superellipsoid(centre, radii, e, nu=10, nv=16):
    u = np.linspace(-np.pi / 2, np.pi / 2, nu + 1)
    v = np.linspace(-np.pi, np.pi, nv + 1)
    U, V = np.meshgrid(u, v, indexing="ij")
    x = radii[0] * sgn_pow(np.cos(U), e) * sgn_pow(np.cos(V), e)
    z = radii[2] * sgn_pow(np.cos(U), e) * sgn_pow(np.sin(V), e)
    y = radii[1] * sgn_pow(np.sin(U), e)
    P = np.stack([x, y, z], -1) + np.array(centre)
    tris = []
    for i in range(nu):
        for j in range(nv):
            a, b, c, d = P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]
            tris += [(a, b, c), (a, c, d)]
    T = np.array(tris, dtype=np.float32)
    # outward winding: face normal should point away from the centre
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); mid = T.mean(1) - np.array(centre)
    flip = np.sum(n * mid, 1) < 0
    T[flip] = T[flip][:, [0, 2, 1]]
    return T.reshape(-1, 3)

def smooth_normals(pos):
    tri = pos.reshape(-1, 3, 3)
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    key = {}
    acc = np.zeros_like(pos)
    rounded = np.round(pos, 5)
    _, inv = np.unique(rounded, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    sums = np.zeros((inv.max() + 1, 3)); np.add.at(sums, inv, np.repeat(fn, 3, axis=0))
    n = sums[inv]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    return n.astype(np.float32)

def pack(scale, body, accent, dark, wide=1.0, name="backpack"):
    s = np.array(scale)
    parts = {  # material: [(centre, radii, exponent)]
        0: [((0, 0, 0), (0.15 * wide, 0.22, 0.10), 0.45)],
        1: [((0, 0.20, 0.005), (0.145 * wide, 0.07, 0.105), 0.5),
            ((0, -0.07, 0.115), (0.11 * wide, 0.11, 0.04), 0.5),
            ((0.165 * wide, -0.10, 0.0), (0.035, 0.10, 0.06), 0.6),
            ((-0.165 * wide, -0.10, 0.0), (0.035, 0.10, 0.06), 0.6)],
        2: [((0, -0.255, 0.02), (0.15 * wide, 0.045, 0.045), 0.6),
            ((0.075, 0.02, -0.105), (0.025, 0.20, 0.012), 0.5),
            ((-0.075, 0.02, -0.105), (0.025, 0.20, 0.012), 0.5)],
    }
    if wide > 1.0:  # large pack: extra top pouch pair
        parts[1] += [((0.07, 0.30, 0.02), (0.05, 0.05, 0.06), 0.55), ((-0.07, 0.30, 0.02), (0.05, 0.05, 0.06), 0.55)]
    prims = []
    for mi, items in parts.items():
        pos = np.concatenate([superellipsoid(np.array(c) * s, np.array(r) * s, e) for c, r, e in items])
        prims.append((pos.astype(np.float32), smooth_normals(pos.astype(np.float32)), None, mi))
    mats = [{"name": f"{name}_{n}", "pbrMetallicRoughness": {"baseColorFactor": c, "metallicFactor": 0.0, "roughnessFactor": 0.88}}
            for n, c in (("body", body), ("accent", accent), ("dark", dark))]
    return prims, mats

os.makedirs("assets/equipment", exist_ok=True)
for fname, scale, wide, cols in (
        ("backpack_small", (0.85, 0.85, 0.85), 1.0, ([0.18, 0.30, 0.16, 1], [0.25, 0.38, 0.21, 1], [0.07, 0.08, 0.07, 1])),
        ("backpack_large", (1.1, 1.25, 1.2), 1.15, ([0.62, 0.45, 0.22, 1], [0.78, 0.30, 0.12, 1], [0.12, 0.10, 0.09, 1]))):
    prims, mats = pack(scale, *cols, wide=wide, name=fname)
    F.build_glb(prims, f"assets/equipment/{fname}.glb", fname, mats)
    print(fname, sum(len(p[0]) // 3 for p in prims), "tris", os.path.getsize(f"assets/equipment/{fname}.glb"), "bytes")
