import textwrap
src=open('render3.py').read()
exec(src.split("pdf=PdfPages")[0])
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
OUT='steps'; import os; os.makedirs(OUT,exist_ok=True)
WID={x['id']:x for x in W}
def ids(*nets): return [x['id'] for x in W if x['net'] in nets]
# ---------------- part shapes as they look on top ----------------
SHAPES={ # (kind, list of rects in hole units, label, label pos)
 'J1':   [('sock',(4.5,7.5,24.5,9.5))],
 'TB':   [('sock',(1.5,12.5,2.5,20.5)),('sock',(7.5,12.5,8.5,20.5))],
 'ADS':  [('sock',(12.5,13.5,22.5,14.5))],
 'SRV':  [('male',(13.5,24.5,16.5,25.5)),('male',(13.5,26.5,16.5,27.5)),('male',(13.5,28.5,16.5,29.5))],
 'BUCK_P':[('buck',PARTS['BUCK_P']['box'])],
 'BUCK_S':[('buck',PARTS['BUCK_S']['box'])],
 'CAPS': [('cap',PARTS['C1']['box']),('cap',PARTS['C2']['box'])],
 'SOIL': [('soil',PARTS['SOIL']['box'])],
}
FILL={'sock':'#222222','male':'#333333','buck':'#ffd9b0','cap':'#cfd8dc','soil':'#b7c6e6'}
def draw_shape(ax,X,key,hl,alpha=1.0):
    for kind,(x0,y0,x1,y1) in SHAPES[key]:
        a,b=sorted([X(x0),X(x1)])
        ec='#e00000' if hl else '#444'; lw=3.2 if hl else 1.0
        if kind=='cap':
            ax.add_patch(Circle(((a+b)/2,(y0+y1)/2),(b-a)/2,fc=FILL[kind],ec=ec,lw=lw,alpha=alpha,zorder=3))
            ax.add_patch(Rectangle((max(a,b)-0.75,y0+0.35),0.45,y1-y0-0.7,fc='#555',ec='none',alpha=alpha,zorder=3.1))   # minus stripe on the U side
        else:
            ax.add_patch(FancyBboxPatch((a,y0),b-a,y1-y0,boxstyle='round,pad=0.02,rounding_size=0.2',fc=FILL[kind],ec=ec,lw=lw,alpha=alpha*(0.92 if kind in('sock','male') else 0.9),zorder=3))
    pins={'J1':[v for v in J1.values()],'TB':[PARTS['U1']['pins'][n] for n in PARTS['U1']['pins']],'ADS':list(PARTS['U2']['pins'].values()),
          'SRV':[p for s in('S1','S2','S3') for p in PARTS[s]['pins'].values()],'BUCK_P':list(PARTS['BUCK_P']['pins'].values()),
          'BUCK_S':list(PARTS['BUCK_S']['pins'].values()),'CAPS':list(PARTS['C1']['pins'].values())+list(PARTS['C2']['pins'].values()),'SOIL':list(PARTS['SOIL']['pins'].values())}[key]
    for c,r in pins:
        ax.add_patch(Rectangle((X(c)-0.2,r-0.2),0.4,0.4,fc='#d4af37' if key in('J1','TB','ADS','SRV') else '#999',ec='k',lw=0.4,alpha=alpha,zorder=4))
def tag(ax,x,y,t,fc='#fff200',fs=10.5,ec='k'):
    ax.text(x,y,t,ha='center',va='center',fontsize=fs,weight='bold',zorder=30,bbox=dict(boxstyle='round,pad=0.25',fc=fc,ec=ec,lw=1.2))
def arrow(ax,frm,to,c='#e00000'):
    ax.annotate('',xy=to,xytext=frm,arrowprops=dict(arrowstyle='-|>',color=c,lw=2.2,mutation_scale=16),zorder=29)
ORDER_TOP=['J1','TB','ADS','SRV','BUCK_P','BUCK_S','CAPS','SOIL']
# ---------------- page frame ----------------
def frame(n,title,lines,draw,side='top',total=None):
    fig=plt.figure(figsize=(13.33,8.0))
    ax=fig.add_axes([0.0,0.0,0.56,0.97]); draw(ax)
    fig.text(0.585,0.93,f'STEP {n}' if isinstance(n,int) else n,fontsize=15,color='#e00000',weight='bold')
    fig.text(0.585,0.875,textwrap.fill(title,30),fontsize=21 if len(title)<=30 else 18,weight='bold',va='top')
    side_txt={'top':'You are looking at the TOP (parts side).\nColumn A is on the LEFT.',
              'bottom':'Board FLIPPED OVER - you are looking at the\nSOLDER SIDE. Column A is on the RIGHT.'}[side]
    fig.text(0.585,0.78,side_txt,fontsize=11.5,va='top',color='white',weight='bold',
             bbox=dict(boxstyle='round,pad=0.45',fc='#2f6b45' if side=='top' else '#7a3b00',ec='none'))
    y=0.67
    for ln in lines:
        if ln=='': y-=0.02; continue
        bullet= not ln.startswith('!') and not ln.startswith('#')
        txt=ln.lstrip('!#')
        wrapped=textwrap.fill(txt,52,subsequent_indent='   ') if bullet else '\n'.join(textwrap.fill(p,60,subsequent_indent='      ') for p in txt.split('\n'))
        col='#c00000' if ln.startswith('!') else '#111'
        fig.text(0.585,y,('•  ' if bullet else '')+wrapped,fontsize=12.2,va='top',color=col,weight='bold' if ln.startswith(('!','#')) else 'normal',linespacing=1.3)
        y-=0.043*(wrapped.count('\n')+1)+0.012
    fn=f'{OUT}/step_{n:02d}.png' if isinstance(n,int) else f'{OUT}/step_00.png'
    fig.savefig(fn,dpi=150); plt.close(fig); return fn
FILES=[]
def board(ax,mirror,title=''):
    X=setup(ax,mirror,title); return X
# ---------------- top-side placement steps ----------------
def top_draw(done,cur,callouts):
    def d(ax):
        X=board(ax,False)
        if 'J1' in done+[cur] or True: pi_area(ax,X)
        for k in done: draw_shape(ax,X,k,False,0.55)
        draw_shape(ax,X,cur,True)
        for t,(c,r),(tc,tr) in callouts:
            arrow(ax,(X(tc),tr),(X(c),r)); tag(ax,X(tc),tr,t)
    return d
def pi_area(ax,X):
    ax.add_patch(Rectangle((X(1.7),-2.9),25.6,12.8,fc='none',ec='#00a000',ls=(0,(5,3)),lw=1.4,zorder=2.5))
    ax.text(X(14.5),3.0,'Pi goes here later\n(leave rows 1-7 empty)',ha='center',va='center',fontsize=9,color='#006400',weight='bold',zorder=5,
            bbox=dict(fc='white',ec='none',alpha=0.8,pad=0.2))
def intro(ax):
    X=board(ax,False)
    tag(ax,X(1),1,'A1',fs=13); arrow(ax,(X(4),-1.6),(X(1.3),0.7))
    tag(ax,X(26),31,'Z31',fs=13)
    ax.text(X(13.5),15.5,'columns  A  B  C ... Z\n(left to right)\n\nrows  1 ... 31\n(top to bottom)',ha='center',va='center',fontsize=15,weight='bold',color='white',zorder=10,
            bbox=dict(fc='#000000',alpha=0.55,ec='none',pad=0.6))
    tag(ax,X(5),8,'E8',fc='#9ef'); arrow(ax,(X(8.5),11.5),(X(5.2),8.4),'#0070c0')
FILES.append(frame('BEFORE YOU START','How to read the pictures',[
 'Every hole has a name: LETTER = column, NUMBER = row.  E8 = column E, row 8.',
 'Row 1 is the edge where the Pi goes - always count rows from there. Row 31 (the far edge) stays empty. Mark hole A1 with a marker on BOTH sides.',
 'Steps 1-8: parts on the TOP.  Steps 9-19: wires on the SOLDER SIDE (drawn flipped, column A on the right).',
 'RED outline / bright colour = do this now.  Faded = already done.',
 '!Never solder with the battery connected.'],intro))
TOPSTEPS=[
 ('J1','Pi socket (2x20 female header)',[
   'Push the 2x20 female header into holes E8 to X9 (2 rows, 20 holes long). Pin 1 is E8.',
   'Flip the board, solder ONE pin at each end, check it sits flat and straight, then solder all 40 pins.',
   'Two 1x20 strips side by side also work.'],
   [('E8',(5,8),(3,4.5)),('X9',(24,9),(22,12))]),
 ('TB','Motor driver sockets (2 x 1x8 female)',[
   'One 1x8 female strip in B13 to B20, one in H13 to H20 (6 holes apart, matching your TB6612).',
   'Trick: plug the TB6612 board into both strips first, then put it on the perfboard - this keeps them the right distance apart. Solder, then pull the TB6612 out again.',
   '!Check: when the TB6612 is plugged in, the pin labelled VM must be at B13 and PWMA at H13. If not, stop and send me a photo.'],
   [('B13',(2,13),(4.5,11)),('H20',(8,20),(11.0,21.5))]),
 ('ADS','ADC socket (1x10 female)',[
   'One 1x10 female strip in M14 to V14.',
   'The ADS1115 plugs in upside-down (as in your photo): its A3 pin goes in M14, VDD pin in V14.'],
   [('M14',(13,14),(13,11.5)),('V14',(22,14),(24.5,11.5))]),
 ('SRV','Servo pins (3 x 1x3 male)',[
   'Three 1x3 male pin strips, short side down:',
   '#   Servo 1: N25 O25 P25\n   Servo 2: N27 O27 P27\n   Servo 3: N29 O29 P29',
   'Column N = brown/black servo wire (-), O = red (+), P = orange/yellow (signal).'],
   [('N25',(14,25),(15.5,21.5)),('P29',(16,29),(18.5,32.3))]),
 ('BUCK_P','MP1584 #1 - 5 V for the Pi',[
   '!FIRST set it to 5.0 V: connect the battery to its IN+ / IN-, put a multimeter on OUT+ / OUT-, turn the little screw until it reads 5.0 V. Disconnect.',
   'Solder a short piece of solid wire into each of its 4 corner holes as legs.',
   'Put the legs in:  IN+ = B23,  IN- = E23,  OUT+ = B29,  OUT- = E29 (4 holes wide: columns B to E). Lay it flat and solder underneath.'],
   [('IN+  B23',(2,23),(2.5,20.6)),('OUT+  B29',(2,29),(3.0,32.6)),('IN-  E23',(5,23),(7.0,20.6)),('OUT-  E29',(5,29),(7.5,32.6))]),
 ('BUCK_S','MP1584 #2 - 5 V for the servos',[
   '!Set it to 5.0 V first, the same way as step 5.',
   'Legs like step 5, but this one is TURNED AROUND (output side up):',
   '#   OUT- = H23    OUT+ = K23\n   IN-  = H29    IN+  = K29\n   (4 holes wide: columns H to K)',
   'Read the labels on the module and match them - the label matters, not which way the text faces.'],
   [('OUT-  H23',(8,23),(6.5,20.6)),('OUT+  K23',(11,23),(12.5,20.6)),('IN-  H29',(8,29),(7.0,32.6)),('IN+  K29',(11,29),(12.5,32.6))]),
 ('CAPS','Capacitors C1 and C2 (470 uF)',[
   'The leg next to the grey stripe on the can is MINUS.',
   'C1:  + leg in S22,  minus leg in U22.',
   'C2:  + leg in S27,  minus leg in U27.',
   'Bend the legs apart a little to reach the holes. Stand them upright.',
   '!Backwards = it can pop. Double-check the stripe before soldering.'],
   [('+ S22',(19,22),(16.5,20.0)),('- U22',(21,22),(23.0,19.4)),('+ S27',(19,27),(16.5,30.8)),('- U27',(21,27),(23.0,31.8))]),
 ('SOIL','Soil sensor module',[
   'Bend its 4 pins down 90 degrees so they point into the board.',
   'Pins go in W20, X20, Y20, Z20:  VCC = W20,  GND = X20,  DO = Y20,  AO = Z20 (read the labels on the module).',
   'The module lies flat below them. Solder the 4 pins, then stick it down with double-sided tape.'],
   [('VCC W20',(23,20),(20.0,17.5)),('AO Z20',(26,20),(26.0,16.2))]),
]
for i,(k,t,lines,co) in enumerate(TOPSTEPS):
    FILES.append(frame(i+1,t,lines,top_draw(ORDER_TOP[:i],k,co),'top'))
# ---------------- solder-side wiring steps ----------------
def bottom_draw(done_ids,cur_ids,extra=None):
    def d(ax):
        X=board(ax,True)
        # every soldered pin as a blob, faint part outlines to orient
        for p,dd in PARTS.items():
            if dd['box'] and p not in('J1',):
                x0,y0,x1,y1=dd['box']; a,b=sorted([X(x0),X(x1)])
                ax.add_patch(Rectangle((a,y0),b-a,y1-y0,fc='white',ec='#ddd',lw=0.8,alpha=0.12,zorder=1.5,ls='--'))
        names={'U1':'TB6612','U2':'ADS1115','BUCK_P':'MP1584 Pi','BUCK_S':'MP1584 servo','SOIL':'soil'}
        for p,(x,y) in {'U1':(5.0,16.5),'U2':(17.5,17.0),'BUCK_P':(3.5,26),'BUCK_S':(9.5,26),'SOIL':(25,26)}.items():
            ax.text(X(x),y,names[p],ha='center',va='center',fontsize=7.5,color='white',weight='bold',zorder=4,bbox=dict(fc='#1d4a2e',ec='none',alpha=0.8,pad=0.15))
        ax.text(X(14.5),3.0,'under the Pi (nothing here on top)',ha='center',fontsize=7.5,color='white',weight='bold',zorder=4,bbox=dict(fc='#1d4a2e',ec='none',alpha=0.8,pad=0.15))
        for xy,(p,pn) in ALLPINS.items():
            if p in('BAT','MOT'): continue
            ax.add_patch(Circle((X(xy[0]),xy[1]),0.3,fc='#c0c0c0',ec='#666',lw=0.6,zorder=2.6))
        for x in W:
            if x['id'] in done_ids:
                xs=[X(c) for c,r in x['pts']]; ys=[r for c,r in x['pts']]
                ax.plot(xs,ys,color='#bdbdbd',lw=2.8 if x['kind'] in('bus','pwr','link') else 1.8,alpha=0.85,solid_capstyle='round',zorder=3)
        ends={}
        for i in cur_ids:
            x=WID[i]; xs=[X(c) for c,r in x['pts']]; ys=[r for c,r in x['pts']]; col=COL[x['net']]
            if x['kind']=='bus':
                ax.plot(xs,ys,color='#d9d9d9',lw=6.5,solid_capstyle='round',zorder=5); ax.plot(xs,ys,color='#333',lw=1.6,zorder=5.1)
            else:
                ax.plot(xs,ys,color='white',lw=6.4,solid_capstyle='round',zorder=5); ax.plot(xs,ys,color=col,lw=4.4,solid_capstyle='round',zorder=5.1)
            segs=list(zip(x['pts'],x['pts'][1:])); L=[math.dist(a,b) for a,b in segs]; j=L.index(max(L)); (c1,r1),(c2,r2)=segs[j]
            ax.text(X((c1+c2)/2),(r1+r2)/2,str(i),fontsize=10,ha='center',va='center',weight='bold',zorder=20,
                    bbox=dict(boxstyle='circle,pad=0.2',fc='white',ec=col if x['net']!='GND' else '#333',lw=2))
            for e in (x['pts'][0],x['pts'][-1]): ends[e]=col
            for v in expand(x['pts'])[1:-1]:
                if v in ALLPINS: ax.add_patch(Circle((X(v[0]),v[1]),0.5,fc='none',ec='#ffd400',lw=2.6,zorder=6))
        for (c,r),col in ends.items():
            ax.text(X(c),r,name(c,r),ha='center',va='center',fontsize=7.8,weight='bold',zorder=25,
                    bbox=dict(boxstyle='round,pad=0.12',fc='#fff200',ec=col,lw=1.8))
        if extra: extra(ax,X)
    return d
def wl(i):
    x=WID[i]; full=expand(x['pts']); L=(len(full)-1)*2.54+10
    route=' > '.join(name(*p) for p in x['pts'])
    return f"#Wire {i}:  {route}   (cut {L:.0f} mm)"
WSTEPS=[
 ('Ground 1: battery and power',[1,2,3,4],[
   'All wires are normal INSULATED wire. Strip 5 mm at each end only.',
   'These 4 carry the most current: use your THICKEST wire (black if you have it).',None,
   ]),
 ('Ground 2: servos and capacitors',[5,6,7,8],[
   'Insulated wire, 5 mm stripped at each end.',None,
   ]),
 ('Ground 3: ADC, soil sensor, Pi',[9,10,11,12],[
   'Insulated wire, 5 mm stripped at each end.',None,
   'Wire 10 sets the ADS1115 address (0x48).',
   'After this step every ground point is connected.']),
 ('Battery + wires (red)',ids('BAT+'),[
   'Use thicker insulated wire (red if you have it). Strip 5 mm at each end only.',None,

   'Insulated wires may cross over other wires. They just must not touch bare metal of a different wire.']),
 ('5 V for the Pi (orange)',ids('5V_PI'),[
   'Thicker insulated wire.',None,
   'Wire 18 is tiny: E9 to F9, the two Pi 5 V pins right next to each other. A short bit of wire or a solder blob.']),
 ('5 V for the servos (pink)',ids('5V_SERVO'),[
   'Thicker insulated wire.',None,
   ]),
 ('3.3 V wires (yellow)',ids('3V3'),[
   'Thin insulated wire from here on.',None,
   ]),
 ('Motor driver control wires (blue / purple)',ids('AIN1','AIN2','BIN1','BIN2'),[None,
   'Follow the bends exactly - they go around the other pins.']),
 ('Servo signal wires (green)',ids('PAN','TILT','LIFT'),[None,
   'They end on the Q pins (signal) of the three servo headers.']),
 ('Sensor wires (I2C + soil)',ids('SDA','SCL','SOIL_PWR','SOIL_AO'),[None,
   'SDA and SCL run up under the Pi area and come back down on the far side. That is fine - nothing is on top there.']),
]
done=[]
n=len(TOPSTEPS)
for t,cur,lines in WSTEPS:
    n+=1; L=[]
    for ln in lines:
        if ln is None: L+= [wl(i) for i in cur]+['']
        else: L.append(ln)
    endc={}
    for x in W:
        for e in (x['pts'][0],x['pts'][-1]): endc.setdefault(e,[]).append(x['id'])
    shared=[f"{name(*e)} ({len(v)} wires: {', '.join(map(str,sorted(v)))})" for e,v in endc.items() if len(v)>=2 and any(i in cur for i in v)]
    if shared: L.append('Pins that get more than one wire end - hold the ends together on the pin and solder once: '+';  '.join(shared))
    FILES.append(frame(n,t,L,bottom_draw(done[:],cur),'bottom')); done+=cur
# battery + motor wires
def bm_extra(ax,X):
    for lab,(c,r),col in [('BATTERY +\n(from switch)',(1,22),COL['BAT+']),('BATTERY -',(1,30),'#111')]:
        ax.add_patch(Circle((X(c),r),0.55,fc=col,ec='white',lw=2,zorder=8)); tag(ax,X(c)+3.2,r,lab,fc='white',fs=9)
    for lab,r in [('LEFT motor',16.5),('RIGHT motor',18.5)]:
        tag(ax,X(1)+3.4,r,lab,fc='white',fs=9)
n+=1
FILES.append(frame(n,'Battery and motor wires',[
 'Push each wire through its hole from the TOP, then solder it underneath.',
 '#Battery + (from your switch)  ->  A22\nBattery -                     ->  A30',
 '#Left motor   ->  A16 and A17\nRight motor  ->  A18 and A19',
 'Motor wires: bend the end over to the pin next to it (B16...B19) and solder it to that pin (wires 23-26).',
 'If a motor later spins the wrong way, just swap its two wires.',
 '!Keep the switch OFF.'],bottom_draw(done[:],ids('MOT_L1','MOT_L2','MOT_R1','MOT_R2'),bm_extra),'bottom'))
# final test
def final(ax):
    X=board(ax,False)
    for k in ORDER_TOP: draw_shape(ax,X,k,False,0.75)
    ax.add_patch(FancyBboxPatch((X(1.7),-2.9),25.6,12.8,boxstyle='round,pad=0,rounding_size=0.5',fc='#3aa655',ec='#e00000',lw=3,alpha=0.85,zorder=9))
    ax.text(X(14.5),2.8,'PI ZERO - FACE DOWN\n(chips facing the board)',ha='center',va='center',fontsize=12,weight='bold',color='white',zorder=10)
    tag(ax,X(3.3),5.5,'SD card\nthis end',fc='white',fs=9)
    tag(ax,X(5.0),16.5,'TB6612',fc='#f4b6b6'); tag(ax,X(17.5),17.3,'ADS1115',fc='#c3d9f2')
n+=1
FILES.append(frame(n,'Test, then plug everything in',[
 '#Multimeter on BEEP mode, switch OFF - these must NOT beep:',
 'A22 to A30,  E9 to A30,  O25 to A30,  E8 to A30',
 '#Switch ON with no modules plugged in:',
 'E9 = 5.0 V,  O25 = 5.0 V,  B13 = battery voltage (7-8.4 V). Switch OFF.',
 '#Plug in (switch OFF):',
 'TB6612 into its sockets (VM at B13, PWMA at H13).  ADS1115 upside-down into M14-V14.',
 'Pi Zero out of its case, FACE DOWN onto the 2x20 socket, SD-card end on the left (column A side).',
 'Servo plugs: brown/black wire on column N.',
 '!Remember the new GPIO pins (motor right 18/25, tilt 20, lift 16, soil power 21) - see page 4 of the PDF.'],final,'top'))
print(len(FILES),'pages')
from PIL import Image
ims=[Image.open(f).convert('RGB') for f in FILES]
ims[0].save(f'{OUT}/tarlAI_soldering_steps.pdf',save_all=True,append_images=ims[1:],resolution=150)
