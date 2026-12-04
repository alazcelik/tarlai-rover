import math, random, copy, numpy as np
from design import *
DIR=[(1,0),(0,1),(-1,0),(0,-1)]
PARTS={ # ref: (kind, pin names, hole)
 'TB1':('tb',['+','-'],1.3), 'TB2':('tb',['+','-'],1.3), 'TB3':('tb',['1','2'],1.3), 'TB4':('tb',['1','2'],1.3),
 'U2':('ads',['VDD','GND','SCL','SDA','ADDR','ALRT','A0','A1','A2','A3'],1.0),
 'SOIL1':('hdr',['VCC','GND','AOUT'],1.0),'SERVO1':('hdr',['SIG','V+','GND'],1.0),'SERVO2':('hdr',['SIG','V+','GND'],1.0),
 'U1':('drv',(['VM','GND','AIN1','AIN2','BIN1','BIN2'],['AOUT1','AOUT2','BOUT1','BOUT2','EEP','NC']),1.0)}
DESC={'TB1':'5.1V logic power in (LM2596 #1)','TB2':'5.8V actuator power in (LM2596 #2)','TB3':'Left track TT motor out','TB4':'Right track TT motor out',
 'U2':'ADS1115 16-bit ADC breakout','SOIL1':'Capacitive soil moisture sensor','SERVO1':'Pan servo MG90S','SERVO2':'Tilt servo MG90S','U1':'DRV8833 dual motor driver breakout','J1':'2x20 keyed box header (40-pin IDC ribbon to the Pi)'}
J1POS=(26,16,15)
def pi_keep(je,jo): return (-200,-200,-199,-199)   # Pi now on its own deck (ribbon cable): no keepout on the board
BOX_L,BOX_W=58.42,8.85     # 2x20 shrouded box header (IDC)
def pins_of(ref,i,j,r):
    kind,names,_=PARTS[ref]; d=DIR[r]; pp=(-d[1],d[0])
    if kind=='tb':  return {n:(i+2*k*d[0],j+2*k*d[1]) for k,n in enumerate(names)}
    if kind=='drv':
        a,b=names; out={n:(i+k*d[0],j+k*d[1]) for k,n in enumerate(a)}
        out.update({n:(i+5*pp[0]+k*d[0],j+5*pp[1]+k*d[1]) for k,n in enumerate(b)}); return out
    return {n:(i+k*d[0],j+k*d[1]) for k,n in enumerate(names)}
def body_of(ref,i,j,r,pins):
    kind=PARTS[ref][0]; d=DIR[r]; pp=(-d[1],d[0])
    xs=[X(a) for a,b in pins.values()]; ys=[Y(b) for a,b in pins.values()]
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
    if kind=='tb':
        e=2.5; a=4.0     # 10.16 long, ~8 deep
        return (x0-(e if d[0] else a), y0-(e if d[1] else a), x1+(e if d[0] else a), y1+(e if d[1] else a))
    if kind=='hdr': return (x0-1.5,y0-1.5,x1+1.5,y1+1.5)
    if kind=='drv': return (x0-2.5,y0-2.5,x1+2.5,y1+2.5)
    if kind=='ads':
        # Adafruit ADS1115: 28.0 x 17.8, header 2.5 mm from one long edge, board on the +90deg side
        e=2.6; bx=[x0-(e if d[0] else 0),x1+(e if d[0] else 0)]; by=[y0-(e if d[1] else 0),y1+(e if d[1] else 0)]
        if pp==(0,1): by=[y0-2.5,y0+15.3]
        if pp==(0,-1): by=[y0-15.3,y0+2.5]
        if pp==(1,0): bx=[x0-2.5,x0+15.3]
        if pp==(-1,0): bx=[x0-15.3,x0+2.5]
        return (bx[0],by[0],bx[1],by[1])
def topkeep(ref,c):
    kind=PARTS[ref][0] if ref in PARTS else 'box'
    if kind in('tb','hdr','box'): return [c.body]
    xs=[X(i) for i,j in c.pins.values()]; ys=[Y(j) for i,j in c.pins.values()]
    # modules sit on female socket strips: block only the socket rows
    rows={}
    for (i,j) in c.pins.values(): rows.setdefault(('j',j) if len({jj for ii,jj in c.pins.values()})<=2 else ('i',i),[]).append((i,j))
    out=[]
    for k,pp in rows.items():
        px=[X(i) for i,j in pp]; py=[Y(j) for i,j in pp]
        out.append((min(px)-1.3,min(py)-1.3,max(px)+1.3,max(py)+1.3))
    return out
def make(pl):
    C={}
    jo=pl.get('_J1',(16,))[0]; je=jo-1; i1=26; pins={}
    for k in range(1,21): pins[str(2*k-1)]=(i1-(k-1),jo); pins[str(2*k)]=(i1-(k-1),je)
    cx=(X(i1-19)+X(i1))/2; cy=(Y(je)+Y(jo))/2
    C['J1']=Comp('J1',DESC['J1'],pins,body=(cx-BOX_L/2,cy-BOX_W/2,cx+BOX_L/2,cy+BOX_W/2),tall=True)
    C['_PI']=pi_keep(je,jo)
    C['J1'].topkeep=[C['J1'].body]
    for ref,(i,j,r) in pl.items():
        if ref.startswith('_'): continue
        p=pins_of(ref,i,j,r); C[ref]=Comp(ref,DESC[ref],p,body=body_of(ref,i,j,r,p),hole=PARTS[ref][2]); C[ref].topkeep=topkeep(ref,C[ref])
    return C
def ov(a,b,g=0.4): return not(a[2]+g<=b[0] or b[2]+g<=a[0] or a[3]+g<=b[1] or b[3]+g<=a[1])
def valid(C):
    allp={}; PI_KEEP=C['_PI']
    for ref,c in C.items():
        if ref.startswith('_'): continue
        for n,(i,j) in c.pins.items():
            if (i,j) in allp: return False,'pin overlap '+ref
            allp[(i,j)]=ref
            x,y=X(i),Y(j)
            if min(x,BW-x,y,BH-y)<1.9: return False,'pin edge '+ref
            if min(math.hypot(x-a,y-b) for a,b in MOUNT)<4.6: return False,'pin mount '+ref
        if ref=='J1': continue
        b=c.body
        if b[0]<-0.01 or b[1]<-0.01 or b[2]>BW+0.01 or b[3]>BH+0.01: return False,'body out '+ref
        for a,q in MOUNT:
            cx=min(max(a,b[0]),b[2]); cy=min(max(q,b[1]),b[3])
            if math.hypot(cx-a,cy-q)<3.0: return False,'body mount '+ref
        if ov(b,PI_KEEP,0): return False,'pi keepout '+ref
    for t in ['TB1','TB2','TB3','TB4']:
        b=C[t].body
        if min(b[0],b[1],BW-b[2],BH-b[3])>2.0: return False,'TB not on perimeter '+t
    refs=[r for r in C if r!='J1' and not r.startswith('_')]
    for k,a in enumerate(refs):
        if ov(C[a].body,C['J1'].body): return False,'J1 '+a
        for bb in refs[k+1:]:
            if ov(C[a].body,C[bb].body): return False,f'overlap {a} {bb}'
    return True,''
def soft(C):
    pen=0
    for t in ['TB1','TB2','TB3','TB4']:       # terminal blocks on the perimeter
        b=C[t].body; m=min(b[0],b[1],BW-b[2],BH-b[3]); pen+=max(0,m-1.0)*8
    # analog / I2C module away from actuator modules
    def cen(r): xs=[X(i) for i,j in C[r].pins.values()]; ys=[Y(j) for i,j in C[r].pins.values()]; return np.mean(xs),np.mean(ys)
    for a in ['U2','SOIL1']:
        for b in ['U1','SERVO1','SERVO2','TB2','TB3','TB4']:
            d=math.dist(cen(a),cen(b)); pen+=max(0,25-d)*1.5
    # left motor terminal toward chassis left (PCB y small), right motor toward chassis right (PCB y large)
    pen+=max(0,cen('TB3')[1]-30)*1.0+max(0,34-cen('TB4')[1])*1.0
    return pen
