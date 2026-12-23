#!/usr/bin/env python3
"""Minimal binary-FBX (v7.x) mesh -> GLB 2.0 converter (no external deps except numpy).
Reads Geometry nodes, triangulates polygons, keeps normals/UVs/material split.
Usage: fbx_to_glb.py in.fbx out.glb [--target-length L] [--forward-axis x|y|z]
"""
import struct, zlib, sys, json
import numpy as np

def read_node(d, pos, ver):
    if ver >= 7500:
        end, nprops, plen, nlen = struct.unpack_from('<QQQB', d, pos); pos += 25
    else:
        end, nprops, plen, nlen = struct.unpack_from('<IIIB', d, pos); pos += 13
    if end == 0:
        return None, pos
    name = d[pos:pos+nlen].decode('latin1'); pos += nlen
    props = []
    for _ in range(nprops):
        t = chr(d[pos]); pos += 1
        if t in 'YCFDLIS' and t != 'S':
            fmt = {'Y':'<h','C':'<?','I':'<i','F':'<f','D':'<d','L':'<q'}[t]
            props.append(struct.unpack_from(fmt, d, pos)[0]); pos += struct.calcsize(fmt)
        elif t in 'fdlib':
            n, enc, clen = struct.unpack_from('<III', d, pos); pos += 12
            raw = d[pos:pos+clen]; pos += clen
            if enc: raw = zlib.decompress(raw)
            dt = {'f':'<f4','d':'<f8','l':'<i8','i':'<i4','b':'u1'}[t]
            props.append(np.frombuffer(raw, dtype=dt, count=n))
        elif t in 'SR':
            n = struct.unpack_from('<I', d, pos)[0]; pos += 4
            raw = d[pos:pos+n]; pos += n
            props.append(raw if t == 'R' else raw.decode('latin1'))
        else:
            raise ValueError('bad prop type ' + t)
    children = []
    while pos < end:
        c, pos = read_node(d, pos, ver)
        if c is None: break
        children.append(c)
    return (name, props, children), end

def parse(path):
    d = open(path, 'rb').read()
    ver = struct.unpack_from('<I', d, 23)[0]
    pos = 27; roots = []
    while pos < len(d) - 40:
        n, pos = read_node(d, pos, ver)
        if n is None: break
        roots.append(n)
    return roots, ver

def find(node, name):
    return [c for c in node[2] if c[0] == name]

def geometries(roots):
    objs = [r for r in roots if r[0] == 'Objects'][0]
    return find(objs, 'Geometry'), objs

def extract(geom):
    v = find(geom, 'Vertices')[0][1][0].reshape(-1, 3)
    idx = find(geom, 'PolygonVertexIndex')[0][1][0]
    # polygons -> triangle fans
    polys, cur = [], []
    for i in idx:
        if i < 0: cur.append(~int(i)); polys.append(cur); cur = []
        else: cur.append(int(i))
    ln = find(geom, 'LayerElementNormal'); lu = find(geom, 'LayerElementUV')
    lm = find(geom, 'LayerElementMaterial')
    def layer(n, dname, iname):
        if not n: return None
        n = n[0]
        mp = find(n, 'MappingInformationType')[0][1][0]
        rf = find(n, 'ReferenceInformationType')[0][1][0]
        data = find(n, dname)[0][1][0]
        ind = find(n, iname); ind = ind[0][1][0] if ind else None
        return mp, rf, data, ind
    N = layer(ln, 'Normals', 'NormalsIndex'); U = layer(lu, 'UV', 'UVIndex')
    M = layer(lm, 'Materials', 'Materials')
    out_pos, out_nrm, out_uv, out_mat = [], [], [], []
    corner = 0
    for pi, poly in enumerate(polys):
        base = corner
        for k in range(1, len(poly) - 1):
            for c in (0, k, k + 1):
                vi = poly[c]; ci = base + c
                out_pos.append(v[vi])
                if N:
                    mp, rf, data, ind = N
                    data = data.reshape(-1, 3)
                    j = ci if mp == 'ByPolygonVertex' else vi
                    if rf == 'IndexToDirect' and ind is not None: j = ind[j]
                    out_nrm.append(data[j])
                if U:
                    mp, rf, data, ind = U
                    data = data.reshape(-1, 2)
                    j = ci if mp == 'ByPolygonVertex' else vi
                    if rf == 'IndexToDirect' and ind is not None: j = ind[j]
                    out_uv.append(data[j])
            out_mat.append(0)
        if M:
            mp, rf, data, ind = M
            m = int(data[pi]) if mp == 'ByPolygon' and len(data) > pi else (int(data[0]) if len(data) else 0)
            for _ in range(len(poly) - 2): out_mat[-(len(poly) - 2) + _] = m
        corner += len(poly)
    pos = np.array(out_pos, dtype=np.float32)
    nrm = np.array(out_nrm, dtype=np.float32) if out_nrm else None
    uv = np.array(out_uv, dtype=np.float32) if out_uv else None
    mat = np.array(out_mat, dtype=np.int32)
    return pos, nrm, uv, mat

def recompute_normals(pos):
    tri = pos.reshape(-1, 3, 3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    l = np.linalg.norm(n, axis=1, keepdims=True); l[l == 0] = 1
    return np.repeat(n / l, 3, axis=0).astype(np.float32)

def build_glb(prims, out, name, materials=None):
    """prims: list of (pos Nx3, nrm Nx3, uv Nx2|None, material_index)"""
    bin_ = bytearray(); views = []; accs = []; meshes_prims = []
    def add(arr, target, comp, typ, mn=None, mx=None):
        while len(bin_) % 4: bin_.append(0)
        views.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": arr.nbytes, "target": target})
        bin_.extend(arr.tobytes())
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": len(arr), "type": typ}
        if mn is not None: a["min"], a["max"] = mn, mx
        accs.append(a); return len(accs) - 1
    for pos, nrm, uv, mi in prims:
        # weld identical vertices -> indexed mesh (smaller file, correct triangle counts in tooling)
        key = np.concatenate([np.round(pos, 6), np.round(nrm, 4)] + ([np.round(uv, 5)] if uv is not None else []), axis=1)
        _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
        pos, nrm = pos[first], nrm[first]
        uv = uv[first] if uv is not None else None
        index = inverse.reshape(-1).astype("<u4" if len(first) > 65535 else "<u2")
        attrs = {"POSITION": add(pos, 34962, 5126, "VEC3", pos.min(0).tolist(), pos.max(0).tolist()),
                 "NORMAL": add(nrm, 34962, 5126, "VEC3")}
        if uv is not None: attrs["TEXCOORD_0"] = add(uv, 34962, 5126, "VEC2")
        ia = add(index, 34963, 5125 if index.dtype == np.dtype("<u4") else 5123, "SCALAR")
        meshes_prims.append({"attributes": attrs, "indices": ia, "material": mi, "mode": 4})
    mats = sorted({p[3] for p in prims})
    palette = [[0.10, 0.10, 0.11, 1], [0.42, 0.43, 0.45, 1], [0.18, 0.15, 0.12, 1], [0.6, 0.6, 0.62, 1]]
    materials = materials or [{"name": f"{name}_mat{i}", "pbrMetallicRoughness": {
        "baseColorFactor": palette[i % len(palette)], "metallicFactor": 0.85 if i % 2 == 0 else 0.6,
        "roughnessFactor": 0.38 if i % 2 == 0 else 0.5}} for i in range(max(mats) + 1)]
    js = {"asset": {"version": "2.0", "generator": "fbx_to_glb.py"}, "scene": 0,
          "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
          "meshes": [{"name": name, "primitives": meshes_prims}], "materials": materials,
          "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(bin_)}]}
    j = json.dumps(js, separators=(',', ':')).encode()
    while len(j) % 4: j += b' '
    while len(bin_) % 4: bin_.append(0)
    total = 12 + 8 + len(j) + 8 + len(bin_)
    with open(out, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<I4s', len(j), b'JSON')); f.write(j)
        f.write(struct.pack('<I4s', len(bin_), b'BIN\0')); f.write(bytes(bin_))

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    roots, ver = parse(src)
    geos, objs = geometries(roots)
    print('FBX version', ver, 'geometries', len(geos))
    for g in geos:
        pos, nrm, uv, mat = extract(g)
        print(g[1][1] if len(g[1]) > 1 else '?', 'tris', len(pos) // 3, 'mats', sorted(set(mat.tolist())),
              'bbox', pos.min(0).round(2).tolist(), pos.max(0).round(2).tolist())
