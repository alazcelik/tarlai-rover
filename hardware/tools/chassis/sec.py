import trimesh,numpy as np, sys
from shapely.geometry import Polygon
def section_polys(m, axis, val):
    """axis: 0,1,2. returns shapely polygons in the other two coords (sorted axes order)"""
    o=[0,0,0];o[axis]=val;n=[0,0,0];n[axis]=1
    s=m.section(plane_origin=o,plane_normal=n)
    if s is None: return []
    keep=[i for i in range(3) if i!=axis]
    T=np.eye(4)
    # map to 2D by dropping axis
    P=np.zeros((4,4));P[0,keep[0]]=1;P[1,keep[1]]=1;P[2,axis]=1;P[2,3]=-val;P[3,3]=1
    p,_=s.to_2D(to_2D=P)
    return p.polygons_full
def report(m,axis,val,label=''):
    for poly in section_polys(m,axis,val):
        print(label,'axis',axis,'=',val,'outer',np.array(poly.bounds).round(2),'area',round(poly.area,1))
        for h in poly.interiors:
            hb=np.array(h.bounds)
            print('    hole c=(%.2f,%.2f) size=(%.2f,%.2f)'%((hb[0]+hb[2])/2,(hb[1]+hb[3])/2,hb[2]-hb[0],hb[3]-hb[1]))
