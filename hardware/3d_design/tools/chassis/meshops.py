import trimesh,numpy as np
def stretch(m,axis,plane,delta,side=+1,tol=0.02):
    """move every vertex on `side` of plane by delta*side along axis; verify crossing faces are prismatic"""
    m=m.copy(); v=m.vertices
    s=(v[:,axis]-plane)*side>0
    cross=s[m.faces].any(1)&~s[m.faces].all(1)
    nmax=np.abs(m.face_normals[cross,axis]).max() if cross.any() else 0
    assert nmax<tol, f'non-prismatic faces crossing plane {plane} (axis {axis}): {nmax}'
    v=v.copy(); v[s,axis]+=delta*side; m.vertices=v; return m
def move(m,d):
    m=m.copy(); m.apply_translation(d); return m
