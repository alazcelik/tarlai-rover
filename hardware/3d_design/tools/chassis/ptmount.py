import trimesh,numpy as np,manifold3d as mf,sys,os
from shapely.geometry import box, Point
from m64 import toM,toT
# ---- parameters (assembly frame: x width, y up, z length; cockpit at -z) ----
CX,CZ   = 42.0, -14.0      # mount centre on roof
TOP     = 80.0             # roof top surface
PAD_H   = 0.0              # pad height above roof
PAD_W,PAD_D,PAD_R = 54.0, 36.0, 4.0
HOLE_DX,HOLE_DZ = 39.0/2, 23.5/2   # pan-tilt base hole pattern 39 x 23.5
PILOT   = 2.2              # self-tap M2.5 (or M2 bolt + nut from inside)
CENTER  = 9.0              # access to horn screw
SLOT_L,SLOT_W = 14.0, 7.0  # servo cable pass-through
SLOT_Z  = CZ + PAD_D/2 + 2 + SLOT_W/2
SWAP=np.array([[1,0,0],[0,0,1],[0,1,0]])     # 2D (X,Y)+extrude Z -> (x=X, y=Z, z=Y)
def prismY(poly,y0,y1):
    ps=getattr(poly,'geoms',[poly])
    t=trimesh.util.concatenate([trimesh.creation.extrude_polygon(p,y1-y0) for p in ps]); t.apply_translation([0,0,y0])
    T=np.eye(4);T[:3,:3]=SWAP;t.apply_transform(T);assert t.volume>0;return toM(t)
def obround(cx,cz,L,W):
    from shapely.geometry import LineString
    return LineString([(cx-(L-W)/2,cz),(cx+(L-W)/2,cz)]).buffer(W/2,resolution=24)
roof=toM(trimesh.load('out6/tarlAI_Roof.stl'))
pad=box(CX-PAD_W/2+PAD_R,CZ-PAD_D/2+PAD_R,CX+PAD_W/2-PAD_R,CZ+PAD_D/2-PAD_R).buffer(PAD_R,resolution=24)
cut=[Point(CX+sx*HOLE_DX,CZ+sz*HOLE_DZ).buffer(PILOT/2,resolution=24) for sx in(-1,1) for sz in(-1,1)]
# centre access: horn screw + the two horn-fixing screws 7 mm either side (their heads would stop the base sitting flat)
from shapely import affinity
acc=affinity.rotate(obround(0,0,21.0,CENTER),90,origin=(0,0)); acc=affinity.translate(acc,CX+0.25,CZ)
cut+=[acc, obround(CX,SLOT_Z,SLOT_L,SLOT_W)]
from shapely.ops import unary_union
holes=unary_union(cut)
m=roof+prismY(pad,TOP-1.0,TOP+PAD_H) if PAD_H>0 else roof
m=m-prismY(holes,TOP-5,TOP+PAD_H+1)
out=toT(m); out.export('out7/tarlAI_Roof_pantilt.stl')
print('watertight',out.is_watertight,out.bounds.round(2).tolist())
