import math, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon
from matplotlib.backends.backend_pdf import PdfPages
from layout import *
COL={'BAT+':'#d62728','5V_PI':'#ff7f0e','5V_SERVO':'#e377c2','3V3':'#b8a000','GND':'#1a1a1a',
     'AIN1':'#1f77b4','AIN2':'#6baed6','BIN1':'#6a3d9a','BIN2':'#b294c7','PAN':'#2ca02c','TILT':'#74c476','SERVO3':'#006d2c',
     'SDA':'#17becf','SCL':'#0b6e78','SOIL_PWR':'#8c564b','SOIL_A0':'#c49c94',
     'MOTOR_L1':'#7f7f7f','MOTOR_L2':'#a6a6a6','MOTOR_R1':'#525252','MOTOR_R2':'#bdbdbd'}
NETLABEL={'BAT+':'Battery + (after switch)','5V_PI':'5 V Pi (MP1584 #2)','5V_SERVO':'5 V servos (MP1584 #1)','3V3':'3.3 V (from Pi)','GND':'Ground',
 'AIN1':'AIN1 GPIO23','AIN2':'AIN2 GPIO24','BIN1':'BIN1 GPIO27','BIN2':'BIN2 GPIO22','PAN':'Pan GPIO12','TILT':'Tilt GPIO13','SERVO3':'Servo 3 GPIO18',
 'SDA':'SDA GPIO2','SCL':'SCL GPIO3','SOIL_PWR':'Soil power GPIO17','SOIL_A0':'Soil analog','MOTOR_L1':'Left motor 1','MOTOR_L2':'Left motor 2','MOTOR_R1':'Right motor 1','MOTOR_R2':'Right motor 2'}
PCOL={'J1':'#fff4c2','BUCK_S':'#f6d0e6','BUCK_P':'#ffe0c0','U1':'#f4c6c6','U2':'#cfe3f7','S1':'#d8f0d0','S2':'#d8f0d0','S3':'#d8f0d0',
      'SOIL':'#ead8cf','C1':'#e0e0e0','C2':'#e0e0e0','BAT':'#ffd6d6','MOT':'#e6e6e6'}
pin_net={}
for x in W:
    for pt in (x['pts'][0],x['pts'][-1]):
        if float(pt[0]).is_integer() and float(pt[1]).is_integer(): pin_net[(int(pt[0]),int(pt[1]))]=x['net']
def setup(ax,mirror,title):
    X=(lambda c:NC+1-c) if mirror else (lambda c:c)
    ax.add_patch(Rectangle((-1.3,-1.6),NC+3.6,30.5-(-1.6)+3.0,fc='#f2f2f2',ec='#bbbbbb',ls='--',lw=1,zorder=0))
    ax.add_patch(Rectangle((-1.3,-1.6),NC+3.6,27.0+1.6,fc='#cfe6cf',ec='#2e6b2e',lw=2,zorder=0))
    ax.plot([-1.6,NC+2.6],[27,27],color='#c00000',ls=(0,(6,3)),lw=1.6,zorder=1)
    ax.text(NC/2+0.5,28.1,'CUT along hole row 27  (rows 27-30 are removed)',ha='center',color='#c00000',fontsize=9,weight='bold')
    for c in range(1,NC+1):
        for r in range(1,31):
            ax.add_patch(Circle((X(c),r),0.17,fc='white' if r<=26 else '#e8e8e8',ec='#9a9a9a',lw=0.5,zorder=1))
    for c in range(1,NC+1):
        ax.text(X(c),-0.95,COLS[c-1],ha='center',va='center',fontsize=7.5,color='#333')
        ax.text(X(c),29.9 if False else 26.75 if False else -0.95,'',fontsize=1)
    for r in range(1,27):
        ax.text(-0.75 if not mirror else NC+1.75,r,str(r),ha='center',va='center',fontsize=7,color='#333')
        ax.text(NC+1.75 if not mirror else -0.75,r,str(r),ha='center',va='center',fontsize=7,color='#333')
    ax.set_xlim(-2.2,NC+3.2); ax.set_ylim(31.2,-2.4); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title,fontsize=12,weight='bold')
    return X
def parts(ax,X,mirror,labels=True,alpha=1.0):
    for p,d in PARTS.items():
        x0,y0,x1,y1=d['box']; a,b=sorted([X(x0) if not mirror else NC+1-x0,X(x1) if not mirror else NC+1-x1])
        ax.add_patch(FancyBboxPatch((a,y0),b-a,y1-y0,boxstyle='round,pad=0.05,rounding_size=0.25',fc=PCOL[p],ec='#555',lw=1,alpha=alpha,zorder=2))
        for pn,(c,r) in d['pins'].items():
            n=pin_net.get((c,r)); ax.add_patch(Circle((X(c),r),0.28,fc=COL.get(n,'#cccccc'),ec='k',lw=0.6,zorder=6))
            if labels and p not in('J1',):
                dx,dy={'U1':(0,0.62 if r==22 else -0.62),'U2':(0,-0.62),'S1':(-0.62,0),'S2':(-0.62,0),'S3':(-0.62,0),'SOIL':(0,-0.62),
                       'BUCK_S':(0,-0.6 if r==7 else 0.6),'BUCK_P':(0,-0.6 if r==7 else 0.6),'C1':(-0.62,0),'C2':(0.62,0),'BAT':(0,0.62),'MOT':(0,0.62)}[p]
                if mirror: dx=-dx
                ax.text(X(c)+dx,r+dy,pn.replace('GND1','GND').replace('GND2','GND').replace('GND3','GND'),ha='center',va='center',fontsize=5.2,zorder=7,
                        bbox=dict(fc='white',ec='none',pad=0.15,alpha=0.85))
    if labels:
        for p,(t,x,y) in {'U1':('TB6612FNG',6.5,19.0),'U2':('ADS1115',18.5,18.6),'BUCK_S':('MP1584 #1\n5V SERVOS',6.0,8.5),'BUCK_P':('MP1584 #2\n5V PI',18.0,8.5),
                          'S1':('SERVO 1\nPAN',12,21.6),'S2':('SERVO 2\nTILT',14,21.6),'S3':('SERVO 3',16,21.6),'SOIL':('SOIL  (V G D A)',21.5,23.0),
                          'C1':('C1',3,23.0),'C2':('C2',17.6,23.0),'BAT':('BATTERY',1.5,27.6) ,'MOT':('MOTORS  L1 L2 R2 R1',7.5,26.2)}.items():
            ax.text(X(x) if not mirror else NC+1-x,y,t,ha='center',va='center',fontsize=7.5,weight='bold',zorder=8,color='#222',
                    bbox=dict(fc='white',ec='none',pad=0.2,alpha=0.7))
    # J1 pin numbers
    for k,(c,r) in J1.items():
        if k in J1FUNC or k in (1,2,39,40):
            ax.text(X(c),r+(-0.55 if r==2 else 0.55),str(k),ha='center',va='center',fontsize=5,zorder=7,color='#333')
def pi_outline(ax,X,mirror):
    a,b=sorted([X(-0.3) if not mirror else NC+1+0.3, X(25.3) if not mirror else NC+1-25.3])
    ax.add_patch(Rectangle((a,1.1),b-a,11.8,fc='none',ec='#008000',ls=(0,(5,3)),lw=1.8,zorder=9))
    ax.text((a+b)/2,12.45,'Pi Zero lies here FACE-DOWN on J1   (keep this area under 9 mm tall: only the 2 bucks lying flat + wires)',ha='center',fontsize=7,color='#006000',zorder=9,
            bbox=dict(fc='white',ec='none',pad=0.2,alpha=0.8))
    sx=X(22.9) if not mirror else NC+1-22.9
    ax.annotate('PIN 1 = hole V3\n(Pi SD-card end\non this side)',xy=(X(22),3),xytext=(X(27.6) if not mirror else NC+1-27.6,4.6),fontsize=7,color='#c00000',weight='bold',
                ha='center',arrowprops=dict(arrowstyle='->',color='#c00000'),zorder=10)
def wires(ax,X,show_ids=True):
    for x in W:
        pts=[(X(c) if False else c,r) for c,r in x['pts']]
        xs=[X(c) if isinstance(c,int) else (X(int(round(c)))+ (c-round(c)) * (1 if X(1)==1 else -1)) for c,r in x['pts']]
        ys=[r for c,r in x['pts']]
        k=x['kind']; col=COL[x['net']]
        if k=='bus': ax.plot(xs,ys,color='#9e9e9e',lw=5.5,solid_capstyle='round',zorder=3); ax.plot(xs,ys,color='#555',lw=1.2,zorder=3.1)
        elif k=='pwr': ax.plot(xs,ys,color=col,lw=3.6,solid_capstyle='round',zorder=4)
        elif k=='link': ax.plot(xs,ys,color=col,lw=2.6,solid_capstyle='round',zorder=4)
        else: ax.plot(xs,ys,color=col,lw=2.0,solid_capstyle='round',zorder=4.5)
        if show_ids and k!='link':
            i=len(xs)//2; mx=(xs[i-1]+xs[i])/2 if len(xs)>1 else xs[0]; my=(ys[i-1]+ys[i])/2 if len(ys)>1 else ys[0]
            ax.text(mx,my,str(x['id']),fontsize=5.6,ha='center',va='center',zorder=11,color='k',bbox=dict(boxstyle='circle,pad=0.12',fc='white',ec=col,lw=0.8))
def legend(fig):
    from matplotlib.lines import Line2D
    hs=[Line2D([0],[0],color='#9e9e9e',lw=5,label='Bare tinned wire (GND bus)')]+[Line2D([0],[0],color=COL[n],lw=3,label=NETLABEL[n]) for n in COL]
    fig.legend(handles=hs,loc='center right',fontsize=7.5,frameon=False,title='Nets',title_fontsize=9)
pdf=PdfPages('tarlAI_perfboard_wiring.pdf')
def page(fn,draw,legend_on=True):
    fig=plt.figure(figsize=(11.69,8.27)); ax=fig.add_axes([0.02,0.02,0.72 if legend_on else 0.96,0.93]); draw(ax)
    if legend_on: legend(fig)
    fig.savefig(fn,dpi=170); pdf.savefig(fig); plt.close(fig)
def p_top(ax):
    X=setup(ax,False,'1. PARTS PLACEMENT - TOP (component side)   board 24 x 26 holes'); parts(ax,X,False); pi_outline(ax,X,False)
    ax.annotate('',xy=(NC/2+0.5,30.6),xytext=(NC/2+0.5,29.2),arrowprops=dict(arrowstyle='->',lw=2,color='#444'))
    ax.text(NC/2+3.5,30.0,'FRONT of rover (battery, motors)',fontsize=8,color='#444')
def p_xray(ax):
    X=setup(ax,False,'2. WIRING - seen from the TOP (x-ray view: wires are underneath)'); parts(ax,X,False,alpha=0.45); wires(ax,X); pi_outline(ax,X,False)
def p_bottom(ax):
    X=setup(ax,True,'3. WIRING - SOLDER SIDE (board flipped left-to-right: column X is now on the left)'); parts(ax,X,True,alpha=0.35); wires(ax,X)
page('1_placement_top.png',p_top); page('2_wiring_xray_top.png',p_xray); page('3_wiring_bottom.png',p_bottom)
pdf_obj=pdf
