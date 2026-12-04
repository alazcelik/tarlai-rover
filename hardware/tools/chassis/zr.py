# simple z-buffer rasterizer, orthographic
import numpy as np, trimesh
from PIL import Image
def rot(el,az):
    el,az=np.radians(el),np.radians(az)
    Rz=np.array([[np.cos(az),-np.sin(az),0],[np.sin(az),np.cos(az),0],[0,0,1]])
    Rx=np.array([[1,0,0],[0,np.cos(el),-np.sin(el)],[0,np.sin(el),np.cos(el)]])
    return Rx@Rz
def raster(meshes, el, az, size=500, colors=None, upy=True, scale=None, center=None):
    V=[];F=[];C=[];off=0
    for i,m in enumerate(meshes):
        v=m.vertices.copy()
        if upy: v=v[:,[0,2,1]]*np.array([1,-1,1])  # y-up -> z-up ; z->-y
        V.append(v);F.append(m.faces+off);off+=len(v)
        col=np.array(colors[i] if colors else [[.8,.5,.2],[.2,.5,.8],[.3,.7,.3],[.8,.3,.3],[.6,.6,.6]][i%5])
        C.append(np.repeat(col[None],len(m.faces),0))
    V=np.vstack(V);F=np.vstack(F);C=np.vstack(C)
    R=rot(-90+el,az)  # camera
    P=V@R.T
    lo,hi=P.min(0),P.max(0)
    if center is None: center=(lo+hi)/2
    if scale is None: scale=0.9*size/max(hi[0]-lo[0],hi[1]-lo[1])
    xy=(P[:,:2]-center[:2])*scale+size/2; xy[:,1]=size-xy[:,1]; z=P[:,2]
    img=np.ones((size,size,3)); zb=np.full((size,size),-1e9)
    tri=V[F]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    nc=n@R.T; L=np.array([0.4,0.5,0.75]);L/=np.linalg.norm(L)
    sh=0.3+0.7*np.abs(nc@L)
    for k in range(len(F)):
        a,b,c=xy[F[k]]; za,zb_,zc=z[F[k]]
        x0=int(max(min(a[0],b[0],c[0]),0));x1=int(min(max(a[0],b[0],c[0])+1,size-1))
        y0=int(max(min(a[1],b[1],c[1]),0));y1=int(min(max(a[1],b[1],c[1])+1,size-1))
        if x1<x0 or y1<y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        w1=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/d
        w2=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/d
        w3=1-w1-w2
        m=(w1>=-1e-6)&(w2>=-1e-6)&(w3>=-1e-6)
        if not m.any(): continue
        zz=w1*za+w2*zb_+w3*zc
        sub=zb[y0:y1+1,x0:x1+1]; upd=m&(zz>sub)
        sub[upd]=zz[upd]; img[y0:y1+1,x0:x1+1][upd]=C[k]*sh[k]
    return (img*255).astype(np.uint8)
def sheet(meshes,out,views=((25,-35),(25,145),(90,0),(0,0),(0,90),(-60,30)),size=420,**kw):
    ims=[raster(meshes,e,a,size,**kw) for e,a in views]
    rows=[np.hstack(ims[i:i+3]) for i in range(0,len(ims),3)]
    Image.fromarray(np.vstack(rows)).save(out)
if __name__=='__main__':
    import sys
    sheet([trimesh.load(f) for f in sys.argv[2:]],sys.argv[1])
