#!/usr/bin/env python3
"""FELLAGUE character inspector. Usage: python3 character_inspector.py assets/mobile/*.glb
Reports, per mesh: open rings (see-through gaps), unskinned vertices, bad weights, NaNs, culling."""
import sys,json,struct,numpy as np
CT={5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def load(p):
    b=open(p,'rb').read();l=struct.unpack('<I',b[12:16])[0]
    return json.loads(b[20:20+l]),b[28+l:]
def acc(j,bn,i):
    a=j['accessors'][i];bv=j['bufferViews'][a['bufferView']];n=NC[a['type']];dt=np.dtype(CT[a['componentType']])
    st=bv.get('byteStride',n*dt.itemsize);o=bv.get('byteOffset',0)+a.get('byteOffset',0)
    raw=np.lib.stride_tricks.as_strided(np.frombuffer(bn,dtype=np.uint8,offset=o),shape=(a['count'],n*dt.itemsize),strides=(st,1)).copy()
    return raw.view(dt).reshape(a['count'],n)
def rings(pos,tris,min_verts=12):
    u,inv=np.unique(np.round(pos,4),axis=0,return_inverse=True);t=inv.reshape(-1)[tris]
    e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
    ue,c=np.unique(e,axis=0,return_counts=True);b=ue[c==1]
    par={}
    def f(x):
        par.setdefault(x,x)
        while par[x]!=x: par[x]=par[par[x]];x=par[x]
        return x
    for a,bb in b: par[f(int(a))]=f(int(bb))
    comps={}
    for a,bb in b: comps.setdefault(f(int(a)),set()).update((int(a),int(bb)))
    return [len(v) for v in comps.values() if len(v)>=min_verts]
def inspect(p):
    j,bn=load(p);issues=0
    print(f"== {p}: {len(j['meshes'])} meshes, {len(j.get('animations',[]))} animations")
    for m in j['meshes']:
        for pr in m['primitives']:
            at=pr['attributes'];pos=acc(j,bn,at['POSITION']).astype(float)
            tris=acc(j,bn,pr['indices']).reshape(-1,3)
            mat=j['materials'][pr['material']] if 'material' in pr else {}
            r=rings(pos,tris);ds=mat.get('doubleSided',False)
            msgs=[]
            if not np.isfinite(pos).all(): msgs.append('NaN positions')
            if 'WEIGHTS_0' in at:
                w=acc(j,bn,at['WEIGHTS_0']).astype(float)
                if (w.sum(1)<0.5).any(): msgs.append(f"{int((w.sum(1)<0.5).sum())} unskinned verts")
            if r and not ds: msgs.append(f"{len(r)} open rings {sorted(r,reverse=True)[:5]} on single-sided material")
            issues+=len(msgs)
            print(f"  {m['name']:24s} tris={len(tris):5d} rings={len(r):2d} doubleSided={ds} -> {'; '.join(msgs) or 'OK'}")
    print(f"  issues: {issues}");return issues
if __name__=='__main__': sys.exit(1 if sum(inspect(p) for p in sys.argv[1:]) else 0)
