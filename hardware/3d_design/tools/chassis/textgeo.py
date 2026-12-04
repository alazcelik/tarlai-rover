import numpy as np
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
def text_poly(s, font='/home/claude/work/Orbitron-900.ttf', size=10, italic_shear=0.0):
    fp=FontProperties(fname=font)
    tp=TextPath((0,0),s,size=size,prop=fp)
    polys=[]
    for verts in tp.to_polygons(closed_only=True):
        if len(verts)>=3: polys.append(Polygon(verts).buffer(0))
    # even-odd composition: sort by area, xor
    polys.sort(key=lambda p:-p.area)
    res=Polygon()
    for p in polys: res=res.symmetric_difference(p)
    res=res.buffer(0)
    if italic_shear: res=affinity.skew(res,xs=italic_shear,origin=(0,0))
    return res
def fit(poly, box_w, box_h, cx, cy, mirror_x=False, mirror_y=False):
    b=poly.bounds; w=b[2]-b[0]; h=b[3]-b[1]
    s=min(box_w/w, box_h/h)
    p=affinity.translate(poly,-(b[0]+b[2])/2,-(b[1]+b[3])/2)
    p=affinity.scale(p,s*(-1 if mirror_x else 1),s*(-1 if mirror_y else 1),origin=(0,0))
    return affinity.translate(p,cx,cy)
