import trimesh, numpy as np, sys, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def render(meshes, out, views=((30,-60),(30,120),(90,-90),(0,0)), colors=None):
    fig=plt.figure(figsize=(16,12))
    allv=np.vstack([m.vertices for m in meshes]); lo,hi=allv.min(0),allv.max(0); c=(lo+hi)/2; r=(hi-lo).max()/2
    for i,(el,az) in enumerate(views):
        ax=fig.add_subplot(2,2,i+1,projection='3d')
        for j,m in enumerate(meshes):
            tri=m.vertices[m.faces]; n=m.face_normals
            light=np.array([0.3,0.5,0.8]);light/=np.linalg.norm(light)
            s=0.35+0.65*np.clip(np.abs(n@light),0,1)
            base=np.array(colors[j] if colors else plt.cm.tab10(j)[:3])
            fc=np.clip(base[None]*s[:,None],0,1)
            ax.add_collection3d(Poly3DCollection(tri,facecolors=fc,edgecolor='none'))
        ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r)
        ax.view_init(el,az);ax.set_box_aspect((1,1,1));ax.set_title(f'el{el} az{az}')
        ax.set_xlabel('x');ax.set_ylabel('y');ax.set_zlabel('z')
    plt.tight_layout();plt.savefig(out,dpi=70)
if __name__=='__main__':
    ms=[trimesh.load(f) for f in sys.argv[2:]]
    render(ms,sys.argv[1])
