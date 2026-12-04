import trimesh,numpy as np,asm,sys
from PIL import Image
def side_mask(meshes,xmax,res=0.25,ylim=(-2,100),zlim=(-75,75)):
    """silhouette (y,z) of all geometry with x<xmax, per-part colour"""
    H=int((ylim[1]-ylim[0])/res);W=int((zlim[1]-zlim[0])/res)
    img=np.ones((H,W,3))
    cols=[[.8,.5,.2],[.2,.5,.8],[.3,.7,.3],[.8,.3,.3],[.55,.55,.55],[.55,.55,.55]]
    for k,m in enumerate(meshes):
        s=m.slice_plane([xmax,0,0],[-1,0,0])
        if s is None or len(s.faces)==0: continue
        tri=s.vertices[s.faces][:,:,1:]  # (y,z)
        from matplotlib.path import Path
        for t in tri:
            lo=t.min(0);hi=t.max(0)
            y0=int((lo[0]-ylim[0])/res);y1=int((hi[0]-ylim[0])/res)+1;z0=int((lo[1]-zlim[0])/res);z1=int((hi[1]-zlim[0])/res)+1
            if y1-y0<1 or z1-z0<1: continue
            Y,Z=np.mgrid[y0:y1,z0:z1]; P=np.c_[(Y.ravel()+.5)*res+ylim[0],(Z.ravel()+.5)*res+zlim[0]]
            inn=Path(t).contains_points(P).reshape(Y.shape)
            img[Y[inn],Z[inn]]=cols[k%6]
    return (img[::-1]*255).astype(np.uint8)
