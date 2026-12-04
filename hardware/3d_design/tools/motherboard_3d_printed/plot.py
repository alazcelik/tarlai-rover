import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from design import *
COL={'5V8':'#d62728','5V1':'#ff7f0e','3V3':'#e6b800','GND':'#222222','SDA':'#1f77b4','SCL':'#17becf','SOIL_A0':'#9467bd',
     'PAN':'#2ca02c','TILT':'#98df8a','AIN1':'#8c564b','AIN2':'#c49c94','BIN1':'#e377c2','BIN2':'#f7b6d2',
     'MTR_L1':'#7f7f7f','MTR_L2':'#bcbd22','MTR_R1':'#aec7e8','MTR_R2':'#ff9896'}
def plot(b,out,title='',failed=()):
    fig,ax=plt.subplots(figsize=(12,9.5))
    ax.add_patch(plt.Rectangle((0,0),BW,BH,fc='#f4efe6',ec='k'))
    for x,y in MOUNT: ax.add_patch(plt.Circle((x,y),1.6,fc='w',ec='k')); ax.add_patch(plt.Circle((x,y),3.5,fc='none',ec='#bbb',ls='--'))
    je=b.comps['J1'].pins['2'][1]; py=Y(je)-2.23
    ax.add_patch(plt.Rectangle((10,py),65,30,fc='none',ec='#888',ls=':',lw=1.5)); ax.text(11,py+27,'Pi Zero 2 W footprint (above J1)',fontsize=8,color='#666')
    for n,ps in b.paths.items():
        for p in ps:
            for a,c in zip(p,p[1:]):
                if a[0]!=c[0]: continue
                ax.plot([X(a[1]),X(c[1])],[Y(a[2]),Y(c[2])],color=COL[n],lw=4 if a[0]==0 else 2.2,ls='-' if a[0]==0 else (0,(2,1)),solid_capstyle='round',zorder=2)
        for v in set(b.vias[n]): ax.add_patch(plt.Circle((X(v[0]),Y(v[1])),0.9,fc='w',ec=COL[n],lw=2,zorder=4))
    for ref,c in b.comps.items():
        for p,(i,j) in c.pins.items():
            k=b.pin[i,j]; n=list(b.nets)[k] if k>=0 else None
            ax.add_patch(plt.Circle((X(i),Y(j)),0.55,fc=COL[n] if n else '#ccc',ec='k',lw=0.5,zorder=5))
        xs=[X(i) for i,j in c.pins.values()]; ys=[Y(j) for i,j in c.pins.values()]
        ax.text(np.mean(xs),max(ys)+1.4,ref,ha='center',fontsize=8,weight='bold',zorder=6)
    ax.set_xlim(-1,BW+1);ax.set_ylim(-1,BH+1);ax.set_aspect('equal')
    from matplotlib.lines import Line2D
    ax.legend(handles=[Line2D([0],[0],color=c,lw=4,label=n+(' (FAILED)' if n in failed else '')) for n,c in COL.items()],loc='upper left',bbox_to_anchor=(1.01,1),fontsize=8)
    ax.set_title(title); plt.tight_layout(); plt.savefig(out,dpi=80); plt.close()
