#!/usr/bin/env python3
"""Create an offline concept overview of the FELLAGUE WORLD terrain/zone layout.
This is a planning preview, not a screenshot from the Godot renderer."""
import re, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from scipy.ndimage import gaussian_filter
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=(root/'systems/world/world_generation/map_data.gd').read_text()
# Parse zone IDs, names, terrain parameters and 5x5 grid from the project source.
grid_text=re.search(r'const GRID := (\[\[.*?\]\])',s,re.S).group(1)
rows=[[int(v) for v in re.findall(r'\d+',r)] for r in re.findall(r'\[([^\[\]]+)\]',grid_text)]
info={}
for m in re.finditer(r'\s*(\d+): \{"name": "([^"]+)", "kind": "([^"]+)", "elev": ([\d.-]+), "amp": ([\d.-]+), "mtn": ([\d.-]+), "val": ([\d.-]+), "ice": ([\d.-]+)',s):
    i=int(m.group(1)); info[i]={'name':m.group(2),'kind':m.group(3),'elev':float(m.group(4)),'amp':float(m.group(5)),'mtn':float(m.group(6)),'val':float(m.group(7)),'ice':float(m.group(8))}
N=360
x=np.linspace(-6000,6000,N); z=np.linspace(-6000,6000,N)
X,Z=np.meshgrid(x,z)
rng=np.random.default_rng(2031)
def fractal(scale, amp):
    g=rng.normal(size=(N,N))
    smooth=gaussian_filter(g, sigma=scale, mode='wrap')
    smooth=(smooth-smooth.mean())/(smooth.std()+1e-8)
    return smooth*amp
# Smooth zone interpolation of authored elevation/relief fields.
base=np.zeros((5,5)); relief=np.zeros((5,5)); mountain=np.zeros((5,5)); valley=np.zeros((5,5)); ice=np.zeros((5,5))
for r in range(5):
  for c in range(5):
    d=info[rows[r][c]]; base[r,c]=d['elev']; relief[r,c]=d['amp']; mountain[r,c]=d['mtn']; valley[r,c]=d['val']; ice[r,c]=d['ice']
# Bilinear interpolation at each terrain sample.
u=np.clip((X+6000)/2400-.5,0,3.999); v=np.clip((Z+6000)/2400-.5,0,3.999)
ci=np.floor(u).astype(int); ri=np.floor(v).astype(int); fu=u-ci; fv=v-ri
fu=fu*fu*(3-2*fu); fv=fv*fv*(3-2*fv)
def blend(a):
  return (a[ri,ci]*(1-fu)+a[ri,ci+1]*fu)*(1-fv)+(a[ri+1,ci]*(1-fu)+a[ri+1,ci+1]*fu)*fv
B,R,M,V,I=map(blend,[base,relief,mountain,valley,ice])
noise=fractal(34,1.0)+fractal(14,.55)+fractal(5,.22)+fractal(2,.08)
# Long alpine spines and carved valleys, with gentler ground near each POI.
ridge_noise=np.abs(fractal(20,1.0)); ridge=np.clip(1-ridge_noise,0,1)**1.55
alpine_noise=np.abs(fractal(55,1.0)); alpine=np.clip(1-alpine_noise,0,1)**1.45
H=B+noise*(R*1.8+2.0)+ridge*M*2.0+alpine*M*1.4
# Perimeter mountain wall: a steep continuous ridge in the outer 680 m.
edge=np.minimum.reduce([X+6000,6000-X,Z+6000,6000-Z])
rim=1-np.clip(edge/680,0,1)
H+=np.maximum(rim,0)**1.35*360
valley_noise=np.abs(fractal(31,1.0)); H-=np.clip(1-valley_noise,0,1)**2*V*1.05
# Branching crevasse fields and low-amplitude wind-sculpted snow ridges.
fracture_noise=np.abs(fractal(8,1.0)); fracture=np.clip((.18-fracture_noise)/.16,0,1)
H-=fracture*I*5.0
H+=fractal(3,.65)*np.clip((3.5-R)/3.5,0,1)
# Rounded, level construction pads blend into the natural terrain; no visible square borders.
def smoothstep(edge0, edge1, value):
  t=np.clip((value-edge0)/(edge1-edge0),0,1)
  return t*t*(3-2*t)
for rr in range(5):
  for cc in range(5):
    zid=rows[rr][cc]; d=info[zid]
    cx=-6000+(cc+.5)*2400; cz=-6000+(rr+.5)*2400
    distance=np.hypot(X-cx,Z-cz)
    weight=1-smoothstep(280,620,distance)
    H=H*(1-weight)+d['elev']*weight
H=np.clip(H,-55,620)
# Terrain palette: snow plains, blue ice fields, exposed slate on steep/high ridges.
ny=np.gradient(H, z, x)[0]**2+np.gradient(H,z,x)[1]**2
slope=np.sqrt(ny)
rock=np.clip((slope-.07)*3.8,0,1)*.82+np.clip((H-65)/100,0,.38)
ice_mask=np.clip((I-.12)*1.15,0,.78)*(1-np.clip(slope*2,0,1))
col_snow=np.array([.70,.80,.91]); col_ice=np.array([.16,.43,.68]); col_rock=np.array([.22,.28,.36])
C=col_snow[None,None,:]*(1-ice_mask[...,None])+col_ice[None,None,:]*ice_mask[...,None]
C=C*(1-rock[...,None])+col_rock[None,None,:]*rock[...,None]
# Soft sun shading, baked only into the preview.
ls=LightSource(azdeg=315,altdeg=42)
shade=ls.hillshade(H, vert_exag=2.2, dx=22.3, dy=22.3)
C=np.clip(C*(.52+.58*shade[...,None]),0,1)
fig=plt.figure(figsize=(18,11),dpi=150,facecolor='#101a28')
fig.text(.055,.95,'FELLAGUE WORLD  /  ANTARCTICA',color='#f1f6fc',fontsize=24,weight='bold')
fig.text(.056,.915,'GLACIAL RANGES  •  CREVASSE FIELDS  •  WIND-SCULPTED SNOW  •  12 × 12 KM',color='#a9c3dc',fontsize=11)
ax=fig.add_axes([.035,.08,.49,.78],facecolor='#18283a')
ax.imshow(C,origin='lower',extent=[-6,6,-6,6],interpolation='bilinear')
# POIs are labels on one continuous landform, not visible square loading cells.
for rr in range(5):
  for cc in range(5):
    zid=rows[rr][cc]; d=info[zid]; cx=-6+(cc+.5)*2.4; cz=-6+(rr+.5)*2.4
    ax.scatter(cx,cz,s=34,marker='o',c='#f5fbff',edgecolors='#31546d',linewidths=.8,zorder=4)
    ax.text(cx,cz+.13,f'{zid:02d}  {d["name"]}',ha='center',va='bottom',fontsize=6.2,color='white',weight='bold',zorder=5,
      bbox=dict(boxstyle='round,pad=.18',fc='#102237',ec='#8fb4ce',alpha=.82,lw=.4))
ax.set_xlim(-6,6); ax.set_ylim(-6,6); ax.set_aspect('equal')
ax.set_xlabel('12 km west  ←  →  12 km east',color='#c5d6e5',labelpad=9)
ax.set_ylabel('12 km south  ←  →  12 km north',color='#c5d6e5',labelpad=9)
ax.tick_params(colors='#9bb1c4',labelsize=8)
for sp in ax.spines.values(): sp.set_color('#58738b')
# 3D terrain view of the exact same generated preview height field.
ax3=fig.add_axes([.55,.09,.43,.76],projection='3d',facecolor='#101a28')
stride=2
ax3.plot_surface(X[::stride,::stride]/1000,Z[::stride,::stride]/1000,H[::stride,::stride],facecolors=C[::stride,::stride],rstride=1,cstride=1,linewidth=0,antialiased=True,shade=False)
ax3.view_init(elev=32,azim=-55); ax3.set_box_aspect((1,1,.46)); ax3.set_xlim(-6,6); ax3.set_ylim(-6,6); ax3.set_zlim(-55,620)
ax3.set_xlabel('km',color='#9bb1c4',labelpad=4); ax3.set_ylabel('km',color='#9bb1c4',labelpad=4); ax3.set_zlabel('elevation (m)',color='#9bb1c4',labelpad=4)
ax3.tick_params(colors='#8ea6bb',labelsize=7,pad=0)
ax3.xaxis.pane.set_facecolor((.07,.12,.18,1)); ax3.yaxis.pane.set_facecolor((.07,.12,.18,1)); ax3.zaxis.pane.set_facecolor((.07,.12,.18,1))
fig.text(.56,.055,'Offline concept preview with noise-softened radial compounds; not a Godot runtime screenshot.',color='#91a8bd',fontsize=8)
out=root/'WORLD_OVERVIEW_PREVIEW.png'
fig.savefig(out,bbox_inches='tight',facecolor=fig.get_facecolor())
print(out)
