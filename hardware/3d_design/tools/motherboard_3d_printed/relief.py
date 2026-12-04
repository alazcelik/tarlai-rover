import sys,pickle,numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
from matplotlib.path import Path
from design import *; import gen
OUT=sys.argv[1]; G=pickle.load(open(OUT+'/geom.pkl','rb'))
RES=0.08; nx,ny=int(BW/RES),int(BH/RES)
xs=(np.arange(nx)+0.5)*RES; ys=(np.arange(ny)+0.5)*RES; XX,YY=np.meshgrid(xs,ys); pts=np.c_[XX.ravel(),YY.ravel()]
def mask(geom):
    m=np.zeros(len(pts),bool)
    if geom is None or geom.is_empty: return m.reshape(ny,nx)
    for p in (geom.geoms if hasattr(geom,'geoms') else [geom]):
        b=p.bounds; sel=(pts[:,0]>=b[0])&(pts[:,0]<=b[2])&(pts[:,1]>=b[1])&(pts[:,1]<=b[3])
        if not sel.any(): continue
        inn=Path(np.array(p.exterior.coords)).contains_points(pts[sel])
        for h in p.interiors: inn&=~Path(np.array(h.coords)).contains_points(pts[sel])
        idx=np.where(sel)[0]; m[idx[inn]]=True
    return m.reshape(ny,nx)
from shapely.geometry import box
plate=box(0,0,BW,BH).buffer(-gen.CORNER_R).buffer(gen.CORNER_R,resolution=16)
inside=mask(plate); holes=mask(G['holes'])
from shapely.geometry import Point
stand=mask(Point(0,0).buffer(0) if False else __import__('shapely.ops',fromlist=['unary_union']).unary_union([Point(x,y).buffer(gen.STAND_OD/2) for x,y in MOUNT]))
# top heightmap
top=np.full((ny,nx),BT); top[mask(G['eng'])]-=gen.ENG
if G['jt'] is not None: top[mask(G['jt'])]=BT-gen.JT_D
# bottom heightmap (seen from below: higher = closer to viewer)
bot=np.zeros((ny,nx)); bot[mask(G['chan'])]=-gen.CH_D; bot[stand]=gen.STAND_H
def shade(h,col,mirror):
    ls=LightSource(azdeg=315,altdeg=40)
    rgb=ls.shade(h*4,cmap=plt.cm.gray,vert_exag=1,blend_mode='overlay',vmin=h.min()*4,vmax=h.max()*4)[:,:,:3]
    base=np.ones((ny,nx,3))*np.array(col)
    img=np.clip(base*(0.55+0.6*rgb.mean(axis=2,keepdims=True)),0,1)
    img[~inside]=1; img[holes&inside]=[0.12,0.12,0.12]
    img=img[::-1]
    return img[:,::-1] if mirror else img
fig,ax=plt.subplots(1,2,figsize=(17,6.6))
ax[0].imshow(shade(top,[0.93,0.88,0.78],False),extent=[0,BW,0,BH]); ax[0].set_title('TOP (component side)')
ax[1].imshow(shade(bot,[0.93,0.88,0.78],True),extent=[0,BW,0,BH]); ax[1].set_title('BOTTOM (wire-channel side, flipped left-to-right)')
for a in ax: a.set_xticks([]); a.set_yticks([])
plt.tight_layout(); plt.savefig(OUT+'/tarlAI_motherboard_preview.png',dpi=110); plt.close()
print('ok')
