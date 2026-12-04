import trimesh,numpy as np
def base_to_asm(m):
    m=m.copy()
    T=np.eye(4)
    # x'=x-34, y'=z+13.72, z'=57.6-y   (rotation about x by -90 + translation)
    T[:3,:3]=[[1,0,0],[0,0,1],[0,-1,0]]; T[:3,3]=[-34,13.72,57.6]
    m.apply_transform(T); return m
def load_all(prefix=''):
    return {k:trimesh.load(prefix+f) for k,f in [('roof','Roof.stl'),('door','Rear_door_ERC.stl'),('cockpit','Front_Cockpit_V2_ERC_B.stl')]} 
