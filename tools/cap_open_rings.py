#!/usr/bin/env python3
"""Seal open joint rings of a skinned GLB with weighted caps (no Blender needed).
Usage: python3 cap_open_rings.py in.glb out.glb [--skip PELVIS]
Each boundary edge of an open ring gets a triangle to the ring centre, wound to match the mesh,
so the hole is sealed even when the ring topology is messy. Skin weights are inherited."""
import json,struct,sys,numpy as np
sys.path.insert(0,__file__.rsplit('/',1)[0])
from character_inspector import load,acc
MIN_VERTS=12
def fix(src,dst,skip=()):
    j,bn=load(src);bn=bytearray(bn)
    def add_acc(arr,ct,typ,target,mm=False):
        while len(bn)%4: bn.append(0)
        off=len(bn);bn.extend(arr.tobytes())
        j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':arr.nbytes,'target':target})
        a={'bufferView':len(j['bufferViews'])-1,'componentType':ct,'count':int(arr.shape[0]),'type':typ}
        if mm:a['min']=[float(x) for x in arr.min(0)];a['max']=[float(x) for x in arr.max(0)]
        j['accessors'].append(a);return len(j['accessors'])-1
    for m in j['meshes']:
        if any(s in m['name'] for s in skip): continue
        pr=m['primitives'][0];at=pr['attributes']
        pos=acc(j,bn,at['POSITION']).astype(np.float32);nor=acc(j,bn,at['NORMAL']).astype(np.float32)
        col=acc(j,bn,at['COLOR_0']).astype(np.float32);jnt=acc(j,bn,at['JOINTS_0']).astype(np.uint8)
        wgt=acc(j,bn,at['WEIGHTS_0']).astype(np.float32);tris=acc(j,bn,pr['indices']).reshape(-1,3).astype(np.uint32)
        u,first,inv=np.unique(np.round(pos,4),axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1);t=inv[tris]
        directed=set()
        for a_,b_,c_ in t: directed.update(((int(a_),int(b_)),(int(b_),int(c_)),(int(c_),int(a_))))
        e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
        ue,c=np.unique(e,axis=0,return_counts=True);bedges=[(int(a_),int(b_)) for a_,b_ in ue[c==1]]
        par={}
        def f(x):
            par.setdefault(x,x)
            while par[x]!=x: par[x]=par[par[x]];x=par[x]
            return x
        for a_,b_ in bedges: par[f(a_)]=f(b_)
        comps={}
        for a_,b_ in bedges: comps.setdefault(f(a_),[]).append((a_,b_))
        mesh_c=pos.mean(0);base=len(pos);P=[];N=[];C=[];J=[];W=[];T=[];sealed=0
        for edges in comps.values():
            ids=sorted({x for e_ in edges for x in e_})
            if len(ids)<MIN_VERTS: continue
            pts=u[ids].astype(np.float64);ctr=pts.mean(0)
            _,_,Vt=np.linalg.svd(pts-ctr,full_matrices=False);nrm=Vt[2]
            if np.dot(nrm,ctr-mesh_c)<0: nrm=-nrm
            reps={i:int(first[i]) for i in ids};new={}
            for i in ids:
                new[i]=base+len(P);P.append(u[i].astype(np.float32));N.append(nrm.astype(np.float32))
                C.append(col[reps[i]]);J.append(jnt[reps[i]]);W.append(wgt[reps[i]])
            aw={}
            for i in ids:
                for jj,ww in zip(jnt[reps[i]],wgt[reps[i]]): aw[int(jj)]=aw.get(int(jj),0)+float(ww)
            top=sorted(aw.items(),key=lambda kv:-kv[1])[:4]
            tj=np.array([k for k,_ in top]+[0]*(4-len(top)),dtype=np.uint8)
            tw=np.array([v for _,v in top]+[0]*(4-len(top)),dtype=np.float32);tw/=max(tw.sum(),1e-9)
            ci=base+len(P);P.append(ctr.astype(np.float32));N.append(nrm.astype(np.float32))
            C.append(np.mean([col[reps[i]] for i in ids],axis=0).astype(np.float32));J.append(tj);W.append(tw)
            for a_,b_ in edges:
                T.append([new[b_],new[a_],ci] if (a_,b_) in directed else [new[a_],new[b_],ci])
            sealed+=1
        print(f"  {m['name']:24s} sealed {sealed} ring(s), +{len(T)} tris")
        if not P: continue
        cat=lambda old,new,dt:np.vstack([old,np.array(new,dtype=dt)])
        at['POSITION']=add_acc(cat(pos,P,np.float32),5126,'VEC3',34962,True)
        at['NORMAL']=add_acc(cat(nor,N,np.float32),5126,'VEC3',34962)
        at['COLOR_0']=add_acc(cat(col,C,np.float32),5126,'VEC3',34962)
        at['JOINTS_0']=add_acc(cat(jnt,J,np.uint8),5121,'VEC4',34962)
        at['WEIGHTS_0']=add_acc(cat(wgt,W,np.float32),5126,'VEC4',34962)
        pr['indices']=add_acc(np.concatenate([tris.reshape(-1),np.array(T,dtype=np.uint32).reshape(-1)]).astype(np.uint32).reshape(-1,1),5125,'SCALAR',34963)
    while len(bn)%4: bn.append(0)
    j['buffers'][0]['byteLength']=len(bn)
    js=json.dumps(j,separators=(',',':')).encode()
    while len(js)%4: js+=b' '
    open(dst,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(bn))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bn),b'BIN\0')+bytes(bn))
if __name__=='__main__':
    sk=sys.argv[sys.argv.index('--skip')+1:] if '--skip' in sys.argv else []
    fix(sys.argv[1],sys.argv[2],sk)
