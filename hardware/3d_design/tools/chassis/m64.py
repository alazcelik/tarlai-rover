import trimesh,numpy as np,manifold3d as mf
def toM(m):
    M=mf.Manifold(mf.Mesh64(vert_properties=np.array(np.asarray(m.vertices),dtype=np.float64,order="C").view(np.ndarray),tri_verts=np.array(np.asarray(m.faces),dtype=np.uint64,order="C").view(np.ndarray)))
    assert M.status()==mf.Error.NoError, M.status(); return M
def toT(M):
    g=M.to_mesh64(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False)
