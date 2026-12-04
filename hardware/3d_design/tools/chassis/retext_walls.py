import trimesh,numpy as np,textgeo
from shapely import affinity
from retext import toM,toT,boxM,prism
TXT='tarlAI'
base=textgeo.text_poly(TXT,italic_shear=12)
# 2D frame = (y, z); text rotated so letter tops point +y, reading along -z (left wall, seen from inside)
p=affinity.rotate(base,-90,origin=(0,0))
pL=textgeo.fit(p,7.0,46,42.25,-35.3)            # 7mm cap height in y, centred where the old text was
pR=affinity.scale(pL,1,-1,origin=(42.25,-35.3))  # right wall seen from inside reads along +z
swap=np.array([[0,0,1],[1,0,0],[0,1,0]])         # (X,Y,Z)->(x=Z, y=X, z=Y)
for f,out,box,pp,(x0,x1) in [('Wall_Left_ERC.stl','wallL_t.stl',([1.2,38.9,-59.2],[2.0,45.6,-12.0]),pL,(1.4,3.0)),
                             ('Wall_Right_ERC.stl','wallR_t.stl',([82.0,38.9,-59.2],[82.8,45.6,-12.0]),pR,(81.0,82.6))]:
    w=toM(trimesh.load(f)); w=w+boxM(*box); w=w-prism(pp,x0,x1,swap); toT(w).export(out)
    t=trimesh.load(out); print(out,t.is_watertight,t.bounds.round(2).tolist(),pp.bounds)
