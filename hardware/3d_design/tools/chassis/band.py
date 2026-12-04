import trimesh,numpy as np
def insert_band(m,axis,c,d):
    """Cut mesh along plane coord[axis]=c, push the far side out by d and stitch the cut with straight walls
    (equivalent to extruding the cross-section at c). Exact, no booleans."""
    n=np.zeros(3);n[axis]=1;o=np.zeros(3);o[axis]=c
    lo=m.slice_plane(o,-n); hi=m.slice_plane(o,n)
    nlo=len(lo.vertices)
    V=np.vstack([lo.vertices,hi.vertices]); F=np.vstack([lo.faces,hi.faces+nlo])
    # weld coincident vertices (cut loops of both halves are computed from the same edges)
    key=np.round(V,6); u,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
    V=V[np.unique(inv,return_index=True)[1]] if False else None
    Vw=np.zeros((len(u),3)); Vw[inv]=np.vstack([lo.vertices,hi.vertices]); F=inv[F]
    onp=np.abs(Vw[:,axis]-c)<1e-6
    side=np.zeros(len(F),bool); side[len(lo.faces):]=True          # faces of far half
    # duplicate plane vertices for far half
    idx=np.where(onp)[0]; dup=np.full(len(Vw),-1); dup[idx]=np.arange(len(idx))+len(Vw)
    V2=np.vstack([Vw,Vw[idx]])
    Ff=F[side]; Ff=np.where(onp[Ff],dup[Ff],Ff); F2=np.vstack([F[~side],Ff])
    far=np.zeros(len(V2),bool); far[len(Vw):]=True; far[:len(Vw)]=(Vw[:,axis]>c+1e-6)
    V2[far,axis]+=d
    # stitch: boundary edges of near half that lie on plane
    Fn=F[~side]; E=np.vstack([Fn[:,[0,1]],Fn[:,[1,2]],Fn[:,[2,0]]])
    pe=E[onp[E].all(1)]
    # keep only edges that are boundary of near half (no reverse edge inside near half)
    es=set(map(tuple,pe)); allE=set(map(tuple,E))
    bnd=[(a,b) for a,b in pe if (b,a) not in allE]
    band=[]
    for a,b in bnd:
        A,B=dup[a],dup[b]; band+= [[b,a,A],[b,A,B]]
    out=trimesh.Trimesh(V2,np.vstack([F2,np.array(band,int).reshape(-1,3)]),process=True)
    out.merge_vertices(); out.remove_unreferenced_vertices()
    return out
