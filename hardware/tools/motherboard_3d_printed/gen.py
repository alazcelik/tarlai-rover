"""Generate the 3D-printable carrier plate (STL via manifold) + equivalent OpenSCAD script."""
import numpy as np, trimesh, manifold3d as mf, math, json
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties, findfont
from design import *
CH_W,CH_D=1.5,1.5          # bottom wire channels
JT_W,JT_D=1.5,0.8          # top jumper grooves (keeps 0.7 mm bridge over a crossing bottom channel)
ENG=0.5                    # top label engraving depth
STAND_H,STAND_OD,M3=6.0,7.0,3.2
CORNER_R=3.0
FONT=findfont(FontProperties(family='DejaVu Sans',weight='bold'))
def M(poly,z0,z1):
    """extrude shapely (multi)polygon to manifold between z0..z1"""
    polys=[poly] if poly.geom_type=='Polygon' else list(poly.geoms)
    out=None
    for p in polys:
        if p.is_empty or p.area<1e-6: continue
        cs=mf.CrossSection([np.array(p.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in p.interiors],mf.FillRule.EvenOdd)
        m=mf.Manifold.extrude(cs,z1-z0).translate([0,0,z0])
        out=m if out is None else out+m
    return out
def text_poly(s,h,x,y,ha='center',va='center',rot=0):
    tp=TextPath((0,0),s,size=h,prop=FontProperties(fname=FONT))
    ps=[Polygon(v).buffer(0) for v in tp.to_polygons(closed_only=True) if len(v)>2]
    ps.sort(key=lambda p:-p.area); g=Polygon()
    for p in ps: g=g.symmetric_difference(p)
    g=g.buffer(0); b=g.bounds; w,hh=b[2]-b[0],b[3]-b[1]
    dx={'center':-(b[0]+b[2])/2,'left':-b[0],'right':-b[2]}[ha]; dy={'center':-(b[1]+b[3])/2,'bottom':-b[1],'top':-b[3]}[va]
    g=affinity.translate(g,dx,dy); g=affinity.rotate(g,rot,origin=(0,0)); return affinity.translate(g,x,y)
def segments(r):
    bot,top=[],[]
    for n,ps in r.paths.items():
        for p in ps:
            for a,b in zip(p,p[1:]):
                if a[0]!=b[0]: continue
                (bot if a[0]==0 else top).append((n,(X(a[1]),Y(a[2])),(X(b[1]),Y(b[2]))))
    return bot,top
def labels(C):
    """top-side engraved text + outlines (shapely)"""
    items=[]
    out=[]
    for ref,c in C.items():
        if c.body is None: continue
        b=c.body; ring=box(*b).exterior.buffer(0.3)
        # keep outline clear of holes
        out.append(ring)
    return out
def build(C,r,extra_text):
    plate=box(0,0,BW,BH).buffer(-CORNER_R).buffer(CORNER_R,resolution=16)
    board=M(plate,0,BT)
    # standoffs (bottom side, z<0)
    for x,y in MOUNT: board=board+M(Point(x,y).buffer(STAND_OD/2,resolution=48),-STAND_H,0.01)
    bot,top=segments(r)
    # bottom channels
    chan=unary_union([LineString([a,b]).buffer(CH_W/2,resolution=12) for n,a,b in bot])
    board=board-M(chan,-0.01,CH_D)
    if top:
        jt=unary_union([LineString([a,b]).buffer(JT_W/2,resolution=12) for n,a,b in top])
        board=board-M(jt,BT-JT_D,BT+0.01)
    # engraved outlines & text on top (kept 0.8 mm away from holes)
    holes_keep=[]
    for ref,c in C.items():
        for p,(i,j) in c.pins.items(): holes_keep.append(Point(X(i),Y(j)).buffer(c.hole/2+0.8))
    for n,v in r.vias.items():
        for (i,j) in v: holes_keep.append(Point(X(i),Y(j)).buffer(1.3))
    keep=unary_union(holes_keep+[Point(x,y).buffer(3.4) for x,y in MOUNT])
    if top: keep=keep.union(jt.buffer(0.5))
    eng=unary_union([g for g in extra_text]).difference(keep)
    board=board-M(eng,BT-ENG,BT+0.01)
    # through holes: pins, jumper holes, M3
    hs=[]
    for ref,c in C.items():
        for p,(i,j) in c.pins.items(): hs.append(Point(X(i),Y(j)).buffer(c.hole/2,resolution=16))
    for n,v in r.vias.items():
        for (i,j) in v: hs.append(Point(X(i),Y(j)).buffer(0.5,resolution=16))
    for x,y in MOUNT: hs.append(Point(x,y).buffer(M3/2,resolution=32))
    board=board-M(unary_union(hs),-STAND_H-1,BT+1)
    build.geom=dict(chan=chan,jt=(jt if top else None),eng=eng,holes=unary_union(hs))
    g=board.to_mesh64(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False), eng
