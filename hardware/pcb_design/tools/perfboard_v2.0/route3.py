import heapq, itertools
from layout3 import *
CROSS=5; BEND=1.2; MAXEND=3; JUNC=2.5
W=[]; node_use={}; edge_use=set(); endcnt={}; tree={n:set() for n in NETS}; connected={n:set() for n in NETS}
def expand(pts):
    out=[pts[0]]
    for (a,b),(c,d) in zip(pts,pts[1:]):
        assert a==c or b==d, pts
        n=max(abs(c-a),abs(d-b)); sx=(c>a)-(c<a); sy=(d>b)-(d<b)
        out+= [(a+sx*i,b+sy*i) for i in range(1,n+1)]
    return out
def corners(path):
    if len(path)<3: return path
    out=[path[0]]
    for p,q,r in zip(path,path[1:],path[2:]):
        if (q[0]-p[0],q[1]-p[1])!=(r[0]-q[0],r[1]-q[1]): out.append(q)
    out.append(path[-1]); return out
def add(net,kind,pts,frm=None,to=None):
    full=expand(pts)
    for i,v in enumerate(full):
        if i in (0,len(full)-1): mode='X'
        else:
            a,b=full[i-1],full[i+1]
            mode='H' if a[1]==b[1]==v[1] else ('V' if a[0]==b[0]==v[0] else 'X')
        node_use.setdefault(v,[]).append((net,mode))
        if v in ALLPINS:
            assert PIN_NET.get(v)==net, (net,pts,v,ALLPINS[v]); connected[net].add(v)
        tree[net].add(v)
    for a,b in zip(full,full[1:]): edge_use.add(frozenset((a,b)))
    for e in (full[0],full[-1]): endcnt[e]=endcnt.get(e,0)+1
    W.append(dict(id=len(W)+1,net=net,kind=kind,pts=corners(full),frm=frm,to=to))
def route(net,src,kind):
    """A* from pin src to the existing tree of `net`"""
    goal={g for g in connected[net]-{src} if endcnt.get(g,0)<MAXEND}
    def h(v): return min(abs(v[0]-g[0])+abs(v[1]-g[1]) for g in goal)
    D=[(1,0),(-1,0),(0,1),(0,-1)]
    start=(src,None); best={start:0}; prev={}
    pq=[(h(src),0,next(cnt),start)]
    while pq:
        f,g,_,st=heapq.heappop(pq)
        v,d=st
        if v in goal and v!=src:
            path=[v]; s=st
            while s in prev: s=prev[s]; path.append(s[0])
            return path[::-1]
        if g>best.get(st,1e9): continue
        # crossing node: must go straight
        crossing = v!=src and any(n!=net for n,m in node_use.get(v,[]))
        for dd in D:
            if crossing and dd!=d: continue
            u=(v[0]+dd[0],v[1]+dd[1])
            if not(1<=u[0]<=NC and 1<=u[1]<=NR): continue
            if frozenset((v,u)) in edge_use: continue
            if u in ALLPINS and u not in goal and PIN_NET.get(u)!=net: continue
            if u in ALLPINS and u not in goal: continue   # unconnected pin of same net: don't run over it
            cost=1+(BEND if d and dd!=d else 0)
            others=[m for n,m in node_use.get(u,[]) if n!=net]
            if others:
                if 'X' in others: continue
                if ('H' in others and dd[0]!=0) or ('V' in others and dd[1]!=0): continue
                if u in goal: continue
                cost+=CROSS
            if u in goal and u not in ALLPINS: cost+=JUNC
            ns=(u,dd); ng=g+cost
            if ng<best.get(ns,1e9):
                best[ns]=ng; prev[ns]=st; heapq.heappush(pq,(ng+h(u),ng,next(cnt),ns))
    return None
cnt=itertools.count()
P=lambda p,pn: PARTS[p]['pins'][pn]
MANUAL=[
 # motor wires: push through the hole next to the pin, solder to the pin
 ('MOT_L1','link',[(1,16),(2,16)],'Left motor wire 1','TB6612 AO1'),
 ('MOT_L2','link',[(1,17),(2,17)],'Left motor wire 2','TB6612 AO2'),
 ('MOT_R2','link',[(1,18),(2,18)],'Right motor wire 2','TB6612 BO2'),
 ('MOT_R1','link',[(1,19),(2,19)],'Right motor wire 1','TB6612 BO1'),
 # battery +
 ('BAT+','pwr',[(1,22),(1,23),(2,23)],'Battery + (A22, from switch)','MP1584 Pi IN+'),
 ('BAT+','pwr',[(1,22),(1,21),(3,21),(3,13),(2,13)],'Battery + (A22)','TB6612 VM'),
 # 5 V
 ('5V_PI','pwr',[(2,29),(4,29),(4,9),(5,9)],'MP1584 Pi OUT+','Pi pin 2 (5V)'),
 ('5V_PI','link',[(6,9),(5,9)],'Pi pin 4 (5V)','Pi pin 2 (5V)'),
 # 3.3 V
 ('3V3','sig',[(5,8),(5,7),(1,7),(1,14),(2,14)],'Pi pin 1 (3V3)','TB6612 VCC'),
 ('3V3','sig',[(5,8),(4,8),(3,8),(3,12),(8,12),(8,13)],'Pi pin 1 (3V3)','TB6612 PWMA'),
 ('3V3','sig',[(8,13),(7,13),(7,16),(8,16)],'TB6612 PWMA','TB6612 STBY'),
 ('3V3','sig',[(8,16),(9,16),(9,19),(8,19)],'TB6612 STBY','TB6612 PWMB'),
 ('3V3','sig',[(8,13),(9,13),(22,13),(22,14)],'TB6612 PWMA','ADS1115 VDD'),
]
SIGS=['AIN1','AIN2','BIN1','BIN2','PAN','TILT','LIFT','SDA','SCL','SOIL_PWR','SOIL_AO']
# ground: one pin per module (each module joins its own GND pins on its board)
GND_ORDER=[('BAT','-'),('BUCK_P','OUT-'),('BUCK_S','IN-'),('U1','GND3'),('S3','-'),('S2','-'),('S1','-'),('C2','-'),('C1','-'),('U2','GND'),('U2','ADDR'),('SOIL','GND'),('J1','34')]
INTERNAL=[(('BUCK_P','IN-'),('BUCK_P','OUT-')),(('BUCK_S','IN-'),('BUCK_S','OUT-')),(('U1','GND1'),('U1','GND3')),(('U1','GND2'),('U1','GND3'))]
def build(order,gorder=None):
    global W,node_use,edge_use,tree,connected,endcnt
    W=[]; node_use={}; edge_use=set(); endcnt={}; tree={n:set() for n in NETS}; connected={n:set() for n in NETS}
    for net,kind,pts,a,b in MANUAL: add(net,kind,pts,a,b)
    total=0
    for net,seq in (('BAT+',[('BUCK_S','IN+'),('C1','+')]),('5V_SERVO',[('BUCK_S','OUT+'),('S1','+'),('S2','+'),('S3','+'),('C2','+')])):
        pins=[P(p,pn) for p,pn in seq]
        if not connected[net]: connected[net]={pins[0]}; tree[net]={pins[0]}; pins=pins[1:]
        for v in pins:
            path=route(net,v,'pwr')
            if path is None: return None
            add(net,'pwr',path); total+=len(path)
    g=[P(p,pn) for p,pn in (gorder or GND_ORDER)]
    connected['GND']={g[0]}; tree['GND']={g[0]}
    for v in g[1:]:
        path=route('GND',v,'sig')
        if path is None: return None
        add('GND','sig',path); total+=len(path)
    for net in order:
        a,b=[P(p,pn) for p,pn in NETS[net]]
        tree[net]={b}; connected[net]={b}
        path=route(net,a,'sig')
        if path is None: return None
        add(net,'sig',path)
        total+=len(path)
    cr=sum(1 for v,l in node_use.items() if len({n for n,m in l})>1)
    return total+6*cr, total, cr
