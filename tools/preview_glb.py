#!/usr/bin/env python3
"""Offline painter's-algorithm preview of a GLB (not a Godot render)."""
import sys, json, struct
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

def load(path):
    d = open(path, "rb").read(); L = struct.unpack_from("<I", d, 12)[0]
    js = json.loads(d[20:20+L]); b = d[28+L:]
    tris = []
    for m in js["meshes"]:
        for p in m["primitives"]:
            a = js["accessors"][p["attributes"]["POSITION"]]; v = js["bufferViews"][a["bufferView"]]
            arr = np.frombuffer(b, "<f4", a["count"]*3, v["byteOffset"]).reshape(-1, 3)
            if "indices" in p:
                ia = js["accessors"][p["indices"]]; iv = js["bufferViews"][ia["bufferView"]]
                dt = {5123: "<u2", 5125: "<u4", 5121: "u1"}[ia["componentType"]]
                arr = arr[np.frombuffer(b, dt, ia["count"], iv["byteOffset"])]
            col = js["materials"][p.get("material", 0)]["pbrMetallicRoughness"].get("baseColorFactor", [.6, .6, .6, 1])[:3]
            tris.append((arr.reshape(-1, 3, 3), col))
    return tris

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    tris = load(src)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), facecolor="#0f1722")
    light = np.array([-0.4, 0.7, 0.6]); light /= np.linalg.norm(light)
    for ax, (ha, va, flip) in zip(axs, [(2, 1, 1), (2, 0, 1)]):
        polys, cols, depth = [], [], []
        for t, c in tris:
            n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12
            sh = np.clip(n @ light, 0, 1)*0.8+0.35
            for i in range(len(t)):
                polys.append(t[i][:, [ha, va]]); cols.append(np.clip(np.array(c)*sh[i]*2.2, 0, 1)); depth.append(t[i][:, 0].mean())
        o = np.argsort(depth) if ha != 0 else np.argsort(depth)
        ax.add_collection(PolyCollection([polys[i] for i in o], facecolors=[cols[i] for i in o], edgecolors="none"))
        ax.autoscale(); ax.set_aspect("equal"); ax.set_facecolor("#1b2838"); ax.axis("off")
    plt.tight_layout(); plt.savefig(dst, dpi=90, facecolor="#0f1722")
