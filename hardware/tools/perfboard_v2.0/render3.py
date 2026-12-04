import math, matplotlib, csv
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, FancyArrowPatch
from matplotlib.lines import Line2D
from matplotlib.backends.backend_pdf import PdfPages
from final_route import *
COL={'BAT+':'#d62728','5V_PI':'#ff7f0e','5V_SERVO':'#e377c2','3V3':'#b39b00','GND':'#1a1a1a',
     'AIN1':'#1f77b4','AIN2':'#6baed6','BIN1':'#6a3d9a','BIN2':'#9e7cc1','PAN':'#2ca02c','TILT':'#5fbf5f','LIFT':'#006d2c',
     'SDA':'#17becf','SCL':'#0b6e78','SOIL_PWR':'#8c564b','SOIL_AO':'#c08b6e',
     'MOT_L1':'#7f7f7f','MOT_L2':'#7f7f7f','MOT_R1':'#555555','MOT_R2':'#555555'}
NETLABEL={'BAT+':'Battery + (after switch)','5V_PI':'5 V for the Pi','5V_SERVO':'5 V for the servos','3V3':'3.3 V (from Pi pin 1)','GND':'Ground',
 'AIN1':'AIN1  GPIO23','AIN2':'AIN2  GPIO24','BIN1':'BIN1  GPIO18','BIN2':'BIN2  GPIO25','PAN':'Servo 1 pan  GPIO12','TILT':'Servo 2 tilt  GPIO20','LIFT':'Servo 3 lift  GPIO16',
 'SDA':'SDA  GPIO2','SCL':'SCL  GPIO3','SOIL_PWR':'Soil power  GPIO21','SOIL_AO':'Soil analog  -> A0','MOT_L1':'Left motor','MOT_R1':'Right motor'}
PCOL={'J1':'#fff4c2','BUCK_S':'#f6d0e6','BUCK_P':'#ffe0c0','U1':'#f4b6b6','U2':'#c3d9f2','S1':'#d8f0d0','S2':'#d8f0d0','S3':'#d8f0d0','SOIL':'#b7c6e6','C1':'#dedede','C2':'#dedede'}
DNR=31   # holes drawn (board has 31 rows; routing only uses 1-30, row 31 stays empty)
BX0,BX1,BY0,BY1=-0.3,27.3,-2.3,34.3     # board outline in hole units
def mk(mirror): return (lambda c: NC+1-c) if mirror else (lambda c: c)
def setup(ax,mirror,title):
    X=mk(mirror)
    a,b=sorted([X(BX0),X(BX1)])
    ax.add_patch(FancyBboxPatch((a,BY0),b-a,BY1-BY0,boxstyle='round,pad=0,rounding_size=0.6',fc='#2f6b45',ec='#1d4a2e',lw=2,zorder=0))
    for r in (-0.75,32.75):
        for c in range(1,25): ax.add_patch(FancyBboxPatch((X(c+0.75)-0.22,r-0.45),0.44,0.9,boxstyle='round,pad=0,rounding_size=0.2',fc='#c9c9c9',ec='none',zorder=1))
    for c in range(1,NC+1):
        for r in range(1,DNR+1):
            ax.add_patch(Circle((X(c),r),0.3,fc='#d9d9d9',ec='none',zorder=1)); ax.add_patch(Circle((X(c),r),0.13,fc='#2f6b45',ec='none',zorder=1.1))
    for c in range(1,NC+1):
        for y in (-3.1,35.1): ax.text(X(c),y,COLS[c-1],ha='center',va='center',fontsize=8,weight='bold',color='#222')
    for r in range(1,DNR+1):
        for x in (-1.25,NC+2.25): ax.text(x,r,str(r),ha='center',va='center',fontsize=7.5,color='#222')
    ax.set_xlim(-2.0,NC+3.0); ax.set_ylim(36.0,-4.2); ax.set_aspect('equal'); ax.axis('off'); ax.set_title(title,fontsize=12.5,weight='bold',pad=4)
    return X
def lab(pn): return pn.replace('GND1','GND').replace('GND2','GND').replace('GND3','GND')
OFF={'U1':lambda c,r:(-0.95 if c==2 else 0.95,0),'U2':lambda c,r:(0,0.8),'BUCK_P':lambda c,r:(0,0.75 if r==23 else -0.75),'BUCK_S':lambda c,r:(0,0.75 if r==23 else -0.75),
     'S1':lambda c,r:(0,-0.62),'S2':lambda c,r:(0,-0.62),'S3':lambda c,r:(0,-0.62),'SOIL':lambda c,r:(0,0.85),'C1':lambda c,r:(0,0.8),'C2':lambda c,r:(0,0.8),
     'BAT':lambda c,r:(0,0),'MOT':lambda c,r:(0,0)}
def parts(ax,X,mirror,alpha=1.0,labels=True):
    for p,d in PARTS.items():
        if d['box'] is None: continue
        x0,y0,x1,y1=d['box']; a,b=sorted([X(x0),X(x1)])
        if d.get('round'):
            ax.add_patch(Circle(((a+b)/2,(y0+y1)/2),(b-a)/2,fc=PCOL[p],ec='#444',lw=1,alpha=alpha,zorder=2))
        else:
            ax.add_patch(FancyBboxPatch((a,y0),b-a,y1-y0,boxstyle='round,pad=0.02,rounding_size=0.25',fc=PCOL[p],ec='#444',lw=1,alpha=alpha,zorder=2))
    for xy,(p,pn) in ALLPINS.items():
        c,r=xy; n=PIN_NET.get(xy)
        if p in('BAT','MOT'):
            ax.add_patch(Circle((X(c),r),0.36,fc=COL[n],ec='white',lw=1.2,zorder=6))
            continue
        ax.add_patch(Rectangle((X(c)-0.27,r-0.27),0.54,0.54,fc=COL.get(n,'#bdbdbd'),ec='k',lw=0.6,zorder=6))
        if labels and p!='J1':
            dx,dy=OFF[p](c,r)
            if mirror: dx=-dx
            ax.text(X(c)+dx,r+dy,lab(pn),ha='center',va='center',fontsize=5.6,zorder=12,bbox=dict(fc='white',ec='none',pad=0.12,alpha=0.85))
    if labels:
        T={'U1':('TB6612FNG',5.0,16.5),'U2':('ADS1115',17.5,17.3),'BUCK_P':('MP1584\n5 V PI',3.5,26),'BUCK_S':('MP1584\n5 V\nSERVO\n(turned)',9.5,26),
           'S1':('SERVO 1 pan',19.9,24.0),'S2':('SERVO 2 tilt',19.9,25.3),'S3':('SERVO 3 lift',19.9,28.0),'SOIL':('SOIL\nSENSOR\n(flat)',25.6,26.5),'C1':('C1',20,23.2),'C2':('C2',20,28.2)}
        for p,(t,x,y) in T.items():
            if p in('S1','S2','S3'): continue
            ax.text(X(x),y,t,ha='center',va='center',fontsize=8,weight='bold',zorder=12,color='#111',bbox=dict(fc='white',ec='none',pad=0.2,alpha=0.75))
        for p,y in (('S1',25),('S2',27),('S3',29)):
            ax.text(X(18.3),y,p.replace('S','SERVO '),ha='center',va='center',fontsize=6.5,weight='bold',zorder=12,bbox=dict(fc='white',ec='none',pad=0.1,alpha=0.8))
        ax.text(X(1),15.0,'MOTOR\nWIRES',ha='center',va='center',fontsize=5.5,weight='bold',color='#333',zorder=12,bbox=dict(fc='white',ec='none',pad=0.1,alpha=0.8))
        ax.text(X(1),20.9 if True else 0,'BAT+',ha='center',va='center',fontsize=5.5,weight='bold',color=COL['BAT+'],zorder=12,bbox=dict(fc='white',ec='none',pad=0.1,alpha=0.8))
        ax.text(X(1),31.0,'BAT-',ha='center',va='center',fontsize=5.5,weight='bold',color='k',zorder=12,bbox=dict(fc='white',ec='none',pad=0.1,alpha=0.8))
        for xy,(p,pn) in ALLPINS.items():
            if p=='MOT': ax.text(X(xy[0])+(-0.75 if not mirror else 0.75),xy[1],{'L1':'L','L2':'L','R1':'R','R2':'R'}[pn],fontsize=5.5,ha='center',va='center',zorder=12,color='#333')
    # J1 pin numbers / functions
    for k,(c,r) in J1.items():
        f=J1FUNC.get(k)
        ax.text(X(c),r+(-0.62 if r==8 else 0.62),str(k),ha='center',va='center',fontsize=4.8,zorder=12,color='#222' if f else '#888')
def pi_outline(ax,X,mirror,txt=True):
    a,b=sorted([X(1.7),X(27.3)])
    ax.add_patch(Rectangle((a,-2.9),b-a,12.8,fc='#7fbf7f' if txt else 'none',alpha=0.12 if txt else 1,ec='none',zorder=8))
    ax.add_patch(Rectangle((a,-2.9),b-a,12.8,fc='none',ec='#00a000',ls=(0,(5,3)),lw=1.8,zorder=9))
    if txt:
        ax.text((a+b)/2,2.6,'PI ZERO lies here, FACE-DOWN on the 2x20 header\n(chips toward the board, SD-card end on the column-A side)\nkeep rows 1-7 empty on top',
                ha='center',va='center',fontsize=8.5,color='#006400',weight='bold',zorder=10,bbox=dict(fc='white',ec='none',pad=0.3,alpha=0.85))
    ax.annotate('pin 1',xy=(X(5),8),xytext=(X(5)+(-2.6 if not mirror else 2.6),5.6),fontsize=7.5,color='#c00000',weight='bold',ha='center',
                arrowprops=dict(arrowstyle='->',color='#c00000',lw=1.2),zorder=12)
def wires(ax,X,ids=True,alpha=1.0):
    for x in W:
        xs=[X(c) for c,r in x['pts']]; ys=[r for c,r in x['pts']]; k=x['kind']; col=COL[x['net']]
        if k=='bus':
            ax.plot(xs,ys,color='#b5b5b5',lw=5.2,solid_capstyle='round',zorder=3,alpha=alpha); ax.plot(xs,ys,color='#3a3a3a',lw=1.3,zorder=3.1,alpha=alpha)
        elif k=='pwr':
            ax.plot(xs,ys,color='white',lw=5.4,solid_capstyle='round',zorder=4); ax.plot(xs,ys,color=col,lw=3.6,solid_capstyle='round',zorder=4.1,alpha=alpha)
        elif k=='link':
            ax.plot(xs,ys,color=col,lw=3.6,solid_capstyle='round',zorder=4.2,alpha=alpha)
        else:
            ax.plot(xs,ys,color='white',lw=3.6,solid_capstyle='round',zorder=5); ax.plot(xs,ys,color=col,lw=2.1,solid_capstyle='round',zorder=5.1,alpha=alpha)
        if ids and k!='link':
            segs=list(zip(x['pts'],x['pts'][1:])); L=[math.dist(a,b) for a,b in segs]; i=L.index(max(L)); (c1,r1),(c2,r2)=segs[i]
            t=0.5 if len(segs)==1 else 0.5
            mx,my=X(c1+(c2-c1)*t),r1+(r2-r1)*t
            if float(mx).is_integer() and float(my).is_integer() and (int(round(NC+1-mx)) if X(1)!=1 else int(mx),int(my)) in ALLPINS: my+=0.5
            ax.text(mx,my,str(x['id']),fontsize=5.8,ha='center',va='center',zorder=13,color='k',weight='bold',
                    bbox=dict(boxstyle='circle,pad=0.14',fc='white',ec=col if x['net']!='GND' else '#666',lw=1.0))
    # same-net pass-through solder points
    for x in W:
        for v in expand(x['pts'])[1:-1]:
            if v in ALLPINS: ax.add_patch(Circle((X(v[0]),v[1]),0.42,fc='none',ec='#ffcc00',lw=1.6,zorder=7))
def legend(fig,x=0.80):
    hs=[Line2D([0],[0],color=COL[n],lw=3.6 if n in('BAT+','5V_PI','5V_SERVO') else 2.2,label=NETLABEL[n]) for n in
        ['GND','BAT+','5V_PI','5V_SERVO','3V3','AIN1','AIN2','BIN1','BIN2','PAN','TILT','LIFT','SDA','SCL','SOIL_PWR','SOIL_AO','MOT_L1','MOT_R1']]+\
       [Line2D([0],[0],color='w',label='Thick line = use thicker wire.\nEvery wire is insulated and goes\nfrom ONE pin to ONE other pin.')]
    fig.legend(handles=hs,loc='center left',bbox_to_anchor=(x,0.5),fontsize=7.6,frameon=False,title='Wire colours',title_fontsize=9)
pdf=PdfPages('tarlAI_perfboard_v3.pdf')
def page(fn,draw,legend_on=True):
    fig=plt.figure(figsize=(11.69,8.27)); ax=fig.add_axes([0.0,0.01,0.80 if legend_on else 0.98,0.95]); draw(ax)
    if legend_on: legend(fig)
    fig.savefig(fn,dpi=180); pdf.savefig(fig); plt.close(fig)
def p_top(ax):
    X=setup(ax,False,'1. PARTS PLACEMENT - TOP (component side) - matches your photo'); parts(ax,X,False); pi_outline(ax,X,False)
    ax.text(X(14),-3.75,'board 26 x 31 holes (7 x 9 cm): columns A-Z, rows 1-31, row 1 = edge nearest the Pi (row 31 stays empty)',ha='center',fontsize=7.5,color='#444')
def p_bottom(ax):
    X=setup(ax,True,'2. WIRING - SOLDER SIDE (board flipped over: column A is now on the RIGHT)'); parts(ax,X,True,alpha=0.28,labels=True); pi_outline(ax,X,True,txt=False); wires(ax,X)
def p_xray(ax):
    X=setup(ax,False,'3. WIRING - seen through the board from the TOP (same wires as page 2)'); parts(ax,X,False,alpha=0.35); pi_outline(ax,X,False,txt=False); wires(ax,X)
page('1_placement_top.png',p_top); page('2_wiring_solder_side.png',p_bottom); page('3_wiring_xray_top.png',p_xray)
# ---------------- 4 overview ----------------
def box(ax,x,y,w,h,t,fc,fs=8.5):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.08',fc=fc,ec='#333',lw=1.2)); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs,weight='bold')
def arr(ax,a,b,c,t='',lw=2.4):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=14,color=c,lw=lw))
    if t: ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+0.13,t,ha='center',fontsize=7.2,color=c,weight='bold')
def p_over(ax):
    ax.set_xlim(0,12); ax.set_ylim(0,8.6); ax.axis('off'); ax.set_title('4. POWER, PIN MAP AND CODE',fontsize=13,weight='bold',loc='left')
    box(ax,0.2,6.4,1.5,1.0,'2S 18650\n7.4 V\n(6.0-8.4 V)','#ffd6d6'); box(ax,2.0,6.45,1.3,0.9,'SWITCH\n(+ fuse\nrecommended)','#eeeeee',7.5)
    arr(ax,(1.7,6.9),(2.0,6.9),COL['BAT+']); box(ax,3.6,6.45,1.3,0.9,'BAT+  A22\nBAT-  A30','#ffd6d6',8); arr(ax,(3.3,6.9),(3.6,6.9),COL['BAT+'])
    box(ax,5.7,7.55,1.9,0.75,'MP1584  5 V PI','#ffe0c0',8); box(ax,5.7,6.55,1.9,0.75,'MP1584  5 V SERVO','#f6d0e6',8); box(ax,5.7,5.55,1.9,0.75,'TB6612 VM\n(battery direct)','#f4b6b6',8)
    for y in (7.92,6.92,5.92): arr(ax,(4.9,6.9),(5.7,y),COL['BAT+'],lw=2)
    box(ax,8.4,7.55,1.7,0.75,'Pi pins 2 + 4','#fff4c2',8); arr(ax,(7.6,7.92),(8.4,7.92),COL['5V_PI'],'5 V')
    box(ax,8.4,6.55,1.7,0.75,'3 servos +  (C2)','#d8f0d0',8); arr(ax,(7.6,6.92),(8.4,6.92),COL['5V_SERVO'],'5 V')
    box(ax,8.4,5.55,1.7,0.75,'2 motors\n(70 % PWM cap)','#e6e6e6',8); arr(ax,(7.6,5.92),(8.4,5.92),'#555','AO/BO')
    ax.text(10.35,7.0,'3.3 V from Pi pin 1 feeds\nTB6612 VCC, STBY, PWMA, PWMB\nand ADS1115 VDD.\nAll grounds are joined by\nblack insulated wires.',fontsize=7.6,va='center')
    ax.add_patch(Rectangle((0.2,0.25),5.6,4.95,fc='white',ec='#333',lw=1))
    ax.text(0.35,5.0,'Pi pin map (NEW - some pins moved to the outer header row)',fontsize=9,weight='bold',va='top')
    rows=[('GPIO23  pin 16','TB6612 AIN1  left motor',''),('GPIO24  pin 18','TB6612 AIN2  left motor',''),('GPIO18  pin 12','TB6612 BIN1  right motor','was GPIO27'),
          ('GPIO25  pin 22','TB6612 BIN2  right motor','was GPIO22'),('GPIO12  pin 32','Servo 1  pan',''),('GPIO20  pin 38','Servo 2  tilt','was GPIO13'),
          ('GPIO16  pin 36','Servo 3  lift','was GPIO18'),('GPIO2 / GPIO3  pins 3, 5','ADS1115 SDA / SCL  (0x48)',''),('GPIO21  pin 40','Soil sensor power','was GPIO17'),
          ('ADS1115 A0','Soil sensor AO',''),('pin 1  3.3 V / pins 2, 4  5 V / pin 34  GND','','')]
    for i,(a,b,c) in enumerate(rows):
        y=4.55-i*0.38; ax.text(0.35,y,a,fontsize=7.6,family='monospace'); ax.text(2.75,y,b,fontsize=7.6)
        if c: ax.text(4.75,y,c,fontsize=7.4,color='#c00000',weight='bold')
    code=("from gpiozero import Motor, OutputDevice\n"
          "import pigpio, time\n"
          "left  = Motor(forward=23, backward=24)\n"
          "right = Motor(forward=18, backward=25)\n"
          "MAX = 0.70            # 6 V motors on an 8.4 V pack\n"
          "left.forward(0.5 * MAX)\n\n"
          "pi = pigpio.pi()      # sudo pigpiod first\n"
          "PAN, TILT, LIFT = 12, 20, 16\n"
          "pi.set_servo_pulsewidth(PAN, 1500)  # 500-2500 us\n\n"
          "soil_power = OutputDevice(21)\n"
          "soil_power.on(); time.sleep(0.05)\n"
          "# read ADS1115 channel A0 here (address 0x48)\n"
          "soil_power.off()")
    ax.add_patch(Rectangle((6.1,0.25),5.7,4.95,fc='#f6f6f6',ec='#333',lw=1))
    ax.text(6.25,5.0,'Starter code for the new pins (Python)',fontsize=9,weight='bold',va='top')
    ax.text(6.25,4.6,code,fontsize=7.8,family='monospace',va='top',linespacing=1.35)
page('4_power_pinmap.png',p_over,legend_on=False)
# ---------------- 5 wire list ----------------
rows=[]
KIND={'bus':'BARE tinned','pwr':'insulated (thick)','link':'solder bridge / wire end','sig':'insulated'}
for x in W:
    full=expand(x['pts']); L=(len(full)-1)*2.54
    via=' > '.join(name(*p) for p in x['pts'][1:-1]) or 'straight'
    thru=[name(*v) for v in full[1:-1] if v in ALLPINS]
    note=('also solder at '+', '.join(thru)) if thru else ''
    rows.append([str(x['id']),x['net'],name(*x['pts'][0]),x['frm'],name(*x['pts'][-1]),x['to'],via,KIND[x['kind']],'-' if x['kind']=='link' else f"{L+10:.0f}",note])
def p_list(ax,chunk,title):
    ax.axis('off'); ax.set_title(title,fontsize=12,weight='bold',loc='left')
    t=ax.table(cellText=[r[:9] for r in chunk],colLabels=['#','Net','From','(what)','To','(what)','Bends at','Wire','Cut mm'],loc='upper left',cellLoc='left',
               colWidths=[0.03,0.075,0.04,0.2,0.04,0.25,0.16,0.12,0.05])
    t.auto_set_font_size(False); t.set_fontsize(6.7); t.scale(1,1.38)
    for (r,c),cell in t.get_celld().items():
        cell.set_linewidth(0.3)
        if r==0: cell.set_facecolor('#333'); cell.get_text().set_color('white'); cell.get_text().set_weight('bold')
        else:
            n=chunk[r-1][1]
            if c==1: cell.get_text().set_color(COL.get(n,'k')); cell.get_text().set_weight('bold')
            if r%2==0: cell.set_facecolor('#f4f4f4')
page('5a_wire_list.png',lambda ax:p_list(ax,rows[:21],f'5. WIRE LIST (1/2) - {len(rows)} wires, all on the SOLDER SIDE  (cut length includes 5 mm stripped at each end)'),legend_on=False)
page('5b_wire_list.png',lambda ax:p_list(ax,rows[21:],'5. WIRE LIST (2/2) - 3.3 V and signal wires'),legend_on=False)
with open('tarlAI_perfboard_v3_wire_list.csv','w',newline='') as f:
    w_=csv.writer(f); w_.writerow(['#','net','from hole','from','to hole','to','bends at','wire','cut length mm','note']); w_.writerows(rows)
# ---------------- 6 build notes ----------------
NOTES=open('notes.txt').read()
def p_notes(ax):
    ax.axis('off'); ax.set_title('6. BUILD NOTES',fontsize=13,weight='bold',loc='left')
    ax.text(0.0,0.985,NOTES,fontsize=7.75,va='top',linespacing=1.42,transform=ax.transAxes)
page('6_build_notes.png',p_notes,legend_on=False)
pdf.close(); print('rendered',len(rows))
