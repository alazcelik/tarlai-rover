import trimesh,numpy as np,manifold3d as mf,textgeo
from shapely.geometry import box
def toM(m):
    M=mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices,np.float32),tri_verts=np.asarray(m.faces,np.uint32)))
    assert M.status()==mf.Error.NoError, M.status(); return M
def toT(M):
    g=M.to_mesh(); t=trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=True); return t
def boxM(lo,hi):
    lo=np.array(lo,float);hi=np.array(hi,float)
    return mf.Manifold.cube((hi-lo).tolist()).translate(lo.tolist())
def prism(poly,z0,z1,swap):
    """extrude 2D poly between z0..z1 along axis; swap maps (X,Y,Z)->target"""
    parts=[]
    for g in getattr(poly,'geoms',[poly]):
        t=trimesh.creation.extrude_polygon(g,z1-z0); t.apply_translation([0,0,z0]); parts.append(t)
    t=trimesh.util.concatenate(parts)
    T=np.eye(4);T[:3,:3]=swap;t.apply_transform(T)
    return toM(t)
if __name__=='__main__':
    TXT='tarlAI'
    # ---- cockpit: raised 1mm text on top face y=65, text plane (x,z)
    c=toM(trimesh.load('Front_Cockpit_V2_ERC_B.stl'))
    c=c-boxM([13,65,-50.6],[70,68,-42.6])            # shave old raised lettering flush with y=65
    p=textgeo.fit(textgeo.text_poly(TXT),60,7.6,41.5,-46.6,mirror_x=True)
    swap=np.array([[1,0,0],[0,0,1],[0,1,0]])          # (X,Y,Z)->(x=X, y=Z, z=Y)
    c=c+prism(p,64.8,66.0,swap)
    toT(c).export('cockpit_t.stl')
    print('cockpit text bounds',p.bounds)
    # ---- door: engraved 1mm text on outer face z=68.5, text plane (x,y), italic
    d=toM(trimesh.load('Rear_door_ERC.stl'))
    d=d+boxM([19.0,44.0,67.2],[65.0,50.5,68.5])        # fill old engraving flush
    p=textgeo.fit(textgeo.text_poly(TXT,italic_shear=12),44,7.6,42.0,47.25)
    d=d-prism(p,67.5,69.5,np.eye(3))
    toT(d).export('door_t.stl')
    print('door text bounds',p.bounds)
    for f in ['cockpit_t.stl','door_t.stl']:
        t=trimesh.load(f); print(f,t.is_watertight,t.bounds.round(2).tolist(),len(t.faces))
