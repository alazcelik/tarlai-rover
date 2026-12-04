import sys, pickle, csv, math, json, numpy as np, trimesh
from shapely.geometry import box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity
from design import *; from place import DESC
import gen
OUT=sys.argv[1]
C,PI,r=pickle.load(open(OUT+'/board.pkl','rb'))
names=list(NETS)
ROLE={'J1':['J1  RIBBON TO PI','J1 TO PI','J1'],'U1':['U1  DRV8833','U1 DRV8833','U1'],'U2':['U2  ADS1115','U2'],'SERVO1':['SERVO1 PAN','PAN','S1'],'SERVO2':['SERVO2 TILT','TILT','S2'],'SOIL1':['SOIL1','SOIL'],
      'TB1':['TB1 5V1 LOGIC','TB1 5V1','5V1'],'TB2':['TB2 5V8 ACT','TB2 5V8','5V8'],'TB3':['TB3 MOTOR L','TB3 MTR L','MTR L'],'TB4':['TB4 MOTOR R','TB4 MTR R','MTR R']}
PINTXT={'TB1':{'+':'+','-':'-'},'TB2':{'+':'+','-':'-'},'SERVO1':{'SIG':'S','V+':'+','GND':'-'},'SERVO2':{'SIG':'S','V+':'+','GND':'-'},
        'SOIL1':{'VCC':'V','GND':'G','AOUT':'A'}}
# ---------- engraved top artwork ----------
bodies=[c.body for k,c in C.items() if c.body]
holes=unary_union([Point(X(i),Y(j)).buffer(c.hole/2+0.9) for c in C.values() for (i,j) in c.pins.values()]+
                  [Point(X(v[0]),Y(v[1])).buffer(1.4) for n in r.vias for v in r.vias[n]]+[Point(x,y).buffer(3.6) for x,y in MOUNT])
art=[]; labels=[]   # (text,x,y,size,rot)
def free(poly,avoid):
    return poly.within(box(0.8,0.8,BW-0.8,BH-0.8)) and not poly.intersects(avoid)
taken=[]
def place_scan(txt,s,x0,y0,rot=0,span=12,step=0.7):
    cand=sorted([(dx,dy) for dx in np.arange(-span,span+0.01,step) for dy in np.arange(-span,span+0.01,step)],key=lambda d:abs(d[0])+abs(d[1]))
    for dx,dy in cand:
        g=gen.text_poly(txt,s,x0+dx,y0+dy,rot=rot)
        if free(g,unary_union([holes]+taken)): art.append(g); taken.append(g.buffer(0.5)); labels.append((txt,x0+dx,y0+dy,s,rot)); return True
    print('not placed',txt); return False
rings=[box(*c.body).exterior.buffer(0.3) for c in C.values()]
jtg=None
from gen import segments
_b,_t=segments(r)
if _t: jtg=unary_union([LineString([a,b]).buffer(gen.JT_W/2) for n,a,b in _t])
for g in rings: art.append(g)
if jtg is not None: taken.append(jtg.buffer(0.6))
taken+= [g.buffer(0.5) for g in rings]
for ref,c in C.items():
    b=c.body
    # pin-1 marker: small ring next to first pin
    p1=list(c.pins.values())[0]; art.append(Point(X(p1[0]),Y(p1[1])).buffer(1.55).exterior.buffer(0.25))
    placed=False
    for txt,size in [(t_,s_) for t_ in ROLE[ref] for s_ in (2.6,2.2,1.9)]:
        for (x,y,rot) in [((b[0]+b[2])/2,b[3]+0.6+size/2,0),((b[0]+b[2])/2,b[1]-0.6-size/2,0),
                          ((b[0]+b[2])/2,(b[1]+b[3])/2,0),(b[0]-0.6-size/2,(b[1]+b[3])/2,90),(b[2]+0.6+size/2,(b[1]+b[3])/2,90)]:
            g=gen.text_poly(txt,size,x,y,rot=rot)
            avoid=unary_union([holes]+taken)
            if free(g,avoid): art.append(g); taken.append(g.buffer(0.6)); labels.append((txt,x,y,size,rot)); placed=True; break
        if placed: break
    if not placed:
        place_scan(ROLE[ref][-1],2.0,(b[0]+b[2])/2,b[3]+1.6)
    for pn,t in PINTXT.get(ref,{}).items():
        i,j=c.pins[pn]; ok=False
        for dx,dy in [(0,-1.9),(0,1.9),(-1.9,0),(1.9,0)]:
            g=gen.text_poly(t,1.8,X(i)+dx,Y(j)+dy)
            if free(g,unary_union([holes]+taken)): art.append(g); taken.append(g.buffer(0.4)); labels.append((t,X(i)+dx,Y(j)+dy,1.8,0)); ok=True; break
# J1 pin numbers at the ends
for pn in ['1','2','39','40']:
    i,j=C['J1'].pins[pn]; dy=1.9 if pn in('1','39') else -1.9; dx=2.2 if pn in('1','2') else -2.2
    g=gen.text_poly(pn,1.7,X(i)+dx,Y(j)+dy)
    if free(g,unary_union([holes]+taken)): art.append(g); taken.append(g.buffer(0.3)); labels.append((pn,X(i)+dx,Y(j)+dy,1.7,0))
# Pi Zero footprint corner marks + title + front arrow
px0,py0,px1,py1=PI; py1=min(py1,BH-0.6)
# J1 pin-1 triangle (match the box header's own pin-1 arrow)
from shapely.geometry import Polygon as _Pg
i1_,j1_=C['J1'].pins['1']; bx=C['J1'].body
tri=_Pg([(bx[2]+0.8,Y(j1_)+1.2),(bx[2]+0.8,Y(j1_)-1.2),(bx[2]+2.6,Y(j1_))])
if free(tri,unary_union([holes]+taken)): art.append(tri); taken.append(tri.buffer(0.4))
place_scan('tarlAI Rover Motherboard v1.1',3.2,42.5,BH-4.5,span=30)
place_scan('FRONT',2.4,2.4,32.5,rot=90,span=20)
mesh,eng=gen.build(C,r,art)
mesh.export(OUT+'/tarlAI_motherboard.stl')
print('stl watertight',trimesh.load(OUT+'/tarlAI_motherboard.stl').is_watertight, mesh.bounds.round(2).tolist())
pickle.dump(labels,open(OUT+'/labels.pkl','wb')); pickle.dump(gen.build.geom,open(OUT+'/geom.pkl','wb'))
