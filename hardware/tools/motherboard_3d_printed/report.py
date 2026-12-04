import sys, pickle, csv, json, math, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from design import *; from place import DESC
from plot import COL
import gen
OUT=sys.argv[1]
C,PI,r=pickle.load(open(OUT+'/board.pkl','rb')); ver=json.load(open(OUT+'/verify.json'))
names=list(NETS)
FUNC={'J1':{'1':'3V3','2':'5V','3':'GPIO2 SDA','4':'5V','5':'GPIO3 SCL','6':'GND','9':'GND','13':'GPIO27','14':'GND','15':'GPIO22','16':'GPIO23',
            '17':'3V3','18':'GPIO24','20':'GND','30':'GND','32':'GPIO12 PWM0','33':'GPIO13 PWM1','34':'GND','39':'GND'}}
RAIL={'5V1':'Rail 1 logic 5.1 V','3V3':'Rail 1 logic 3.3 V','5V8':'Rail 2 actuator 5.8 V','GND':'Common star ground'}
def seglen(n):
    L=0
    for p in r.paths[n]:
        for a,b in zip(p,p[1:]):
            if a[0]==b[0]: L+=P
    return L
jumpers=[]
for n in names:
    for p in r.paths[n]:
        for k,(a,b) in enumerate(zip(p,p[1:])):
            if a[0]==0 and b[0]==1:
                # find where it comes back down
                for c,d in zip(p[k+1:],p[k+2:]):
                    if c[0]==1 and d[0]==0: jumpers.append((n,(X(a[1]),Y(a[2])),(X(c[1]),Y(c[2])))); break
# ---------- netlist CSV ----------
with open(OUT+'/tarlAI_motherboard_netlist.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['net','class','pin (ref.pin)','function','X mm','Y mm','net channel length mm','top jumpers on net'])
    for n in names:
        cls=RAIL.get(n,'signal' if n not in SENS else ('I2C' if n in('SDA','SCL') else 'analog'))
        for ref,pn in NETS[n]:
            i,j=C[ref].pins[pn]
            w.writerow([n,cls,f'{ref}.{pn}',FUNC.get(ref,{}).get(pn,pn),X(i),Y(j),round(seglen(n),1),sum(1 for q in jumpers if q[0]==n)])
with open(OUT+'/tarlAI_motherboard_placement.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['ref','part','pin 1 X mm','pin 1 Y mm','row direction','body X0','body Y0','body X1','body Y1','all pins (name@X,Y)'])
    for ref,c in C.items():
        pins=list(c.pins.items()); (i0,j0)=pins[0][1]; (i1,j1)=pins[1][1] if len(pins)>1 else pins[0][1]
        ang={(1,0):'+X (0 deg)',(-1,0):'-X (180 deg)',(0,1):'+Y (90 deg)',(0,-1):'-Y (270 deg)'}.get((int(np.sign(i1-i0)),int(np.sign(j1-j0))),'')
        w.writerow([ref,DESC.get(ref,c.desc),X(i0),Y(j0),ang,*[round(v,2) for v in c.body],' '.join(f'{p}@{X(i)},{Y(j)}' for p,(i,j) in pins)])
with open(OUT+'/tarlAI_motherboard_jumpers.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['jumper','net','hole A X','hole A Y','hole B X','hole B Y','length mm'])
    for k,(n,a,b) in enumerate(jumpers,1): w.writerow([f'JP{k}',n,a[0],a[1],b[0],b[1],round(math.dist(a,b),1)])
# ---------- wiring maps ----------
def draw(ax,mirror,title):
    t=(lambda x:BW-x) if mirror else (lambda x:x)
    ax.add_patch(plt.Rectangle((0,0),BW,BH,fc='#efe8da',ec='k',lw=1.2))
    for x,y in MOUNT: ax.add_patch(plt.Circle((t(x),y),1.6,fc='w',ec='k')); ax.add_patch(plt.Circle((t(x),y),3.5,fc='none',ec='#999',ls='--',lw=0.8))
    for ref,c in C.items():
        b=c.body; x0,x1=sorted([t(b[0]),t(b[2])])
        ax.add_patch(plt.Rectangle((x0,b[1]),x1-x0,b[3]-b[1],fc='none',ec='#8a8070',lw=0.8,ls='-' if not mirror else ':'))
    px0,py0,px1,py1=PI; x0,x1=sorted([t(px0),t(px1)])
    ax.add_patch(plt.Rectangle((x0,py0),x1-x0,py1-py0,fc='none',ec='#777',ls=(0,(4,3)),lw=1)); 
    for n,ps in r.paths.items():
        for p in ps:
            for a,b in zip(p,p[1:]):
                if a[0]!=b[0]: continue
                bottom=a[0]==0
                if mirror and not bottom: continue
                if not mirror and bottom:
                    ax.plot([t(X(a[1])),t(X(b[1]))],[Y(a[2]),Y(b[2])],color=COL[n],lw=1.2,alpha=0.35,solid_capstyle='round',zorder=2); continue
                ax.plot([t(X(a[1])),t(X(b[1]))],[Y(a[2]),Y(b[2])],color=COL[n],lw=4.2 if bottom else 3,ls='-' if bottom else (0,(1.5,0.8)),solid_capstyle='round',zorder=3)
    for k,(n,a,b) in enumerate(jumpers,1):
        for q in (a,b): ax.add_patch(plt.Circle((t(q[0]),q[1]),0.95,fc='w',ec=COL[n],lw=2,zorder=5))
        ax.text(t((a[0]+b[0])/2),(a[1]+b[1])/2+1.3,f'JP{k}',ha='center',fontsize=6.5,color='k',weight='bold',zorder=7,
                bbox=dict(fc='w',ec='none',pad=0.4,alpha=0.85))
    for ref,c in C.items():
        for pn,(i,j) in c.pins.items():
            k=r.pin[i,j]; n=names[k] if k>=0 else None
            ax.add_patch(plt.Circle((t(X(i)),Y(j)),0.62,fc=COL[n] if n else '#d0d0d0',ec='k',lw=0.5,zorder=6))
            if ref!='J1' and n: ax.text(t(X(i)),Y(j)-1.6,pn,ha='center',va='top',fontsize=4.6,zorder=7)
        b=c.body; ax.text(t((b[0]+b[2])/2),b[3]+0.5,ref,ha='center',va='bottom',fontsize=7.5,weight='bold',zorder=7)
    # J1 pin numbers
    for pn,(i,j) in C['J1'].pins.items():
        k=r.pin[i,j]
        if k>=0: ax.text(t(X(i)),Y(j)+(1.0 if int(pn)%2 else -1.0),pn,ha='center',va='bottom' if int(pn)%2 else 'top',fontsize=4.6,zorder=7)
    ax.set_xlim(-2,BW+2); ax.set_ylim(-2,BH+2); ax.set_aspect('equal'); ax.set_title(title,fontsize=11); ax.set_xticks(range(0,86,10)); ax.set_yticks(range(0,66,10))
    ax.tick_params(labelsize=7); ax.grid(alpha=0.15)
for mirror,fn,title in [(True,'tarlAI_wiring_bottom.png','BOTTOM (wire side) - as seen when the board is flipped over left-to-right'),
                        (False,'tarlAI_wiring_top.png','TOP (component side) - dashed = top jumper wires, faint = bottom channels')]:
    fig,ax=plt.subplots(figsize=(12.5,9.8)); draw(ax,mirror,title)
    hs=[Line2D([0],[0],color=COL[n],lw=4,label=n) for n in names]
    ax.legend(handles=hs,loc='upper left',bbox_to_anchor=(1.01,1),fontsize=8,title='Nets',title_fontsize=9)
    plt.tight_layout(); plt.savefig(OUT+'/'+fn,dpi=150); plt.close()
json.dump({'jumpers':[(n,a,b) for n,a,b in jumpers]},open(OUT+'/jumpers.json','w'))
print('jumpers',len(jumpers),[j[0] for j in jumpers])
