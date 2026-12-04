import sys, json, math, csv, pickle, numpy as np, trimesh
from shapely.geometry import LineString, Point, box, Polygon
from shapely.ops import unary_union
from design import *; from place import *; from pf import PF
from anneal import ORDER, NV, JW
import gen
OUT=sys.argv[2]
pl=eval(open(sys.argv[1]).read().split('\n#')[0]); C=make(pl); assert valid(C)[0]
PI=C.pop('_PI'); C={k:v for k,v in C.items() if not k.startswith('_')}
best=None
for seed in range(int(sys.argv[3]) if len(sys.argv)>3 else 6):
    import random; random.seed(seed)
    o=ORDER[:-1]; 
    if seed: random.shuffle(o)
    r=PF(C,NETS,via_cost=90,top_cost=6,net_via=NV); res=r.run(o+['GND'],iters=80)
    if not res[0]: continue
    r.cleanup(JW); r.cleanup2(JW); assert not r.conflicts()
    assert all(r.paths[n] for n in NETS if len(NETS[n])>1), 'net lost'
    print('seed',seed,{n:len(v)//2 for n,v in r.vias.items() if v},flush=True)
    sc=sum(JW[n]*len(v)/2 for n,v in r.vias.items())+r.stats()[1]
    if best is None or sc<best[0]: best=(sc,r)
r=best[1]; pickle.dump((pl,r.paths,{n:sorted(v) for n,v in r.vias.items()}),open(OUT+'/route.pkl','wb'))
print('jumpers',{n:len(v)//2 for n,v in r.vias.items() if v},'len',r.stats())
# ---------------- verification on real geometry ----------------
def net_geom(n,layer):
    segs=[]
    for p in r.paths[n]:
        for a,b in zip(p,p[1:]):
            if a[0]==b[0]==layer: segs.append(LineString([(X(a[1]),Y(a[2])),(X(b[1]),Y(b[2]))]))
    w=(gen.CH_W if layer==0 else gen.JT_W)/2
    g=[s.buffer(w,resolution=12) for s in segs]
    return unary_union(g) if g else Polygon()
def net_holes(n):
    hs=[]
    for ref,pn in NETS[n]:
        i,j=C[ref].pins[pn]; hs.append(Point(X(i),Y(j)).buffer(C[ref].hole/2))
    for v in r.vias[n]: hs.append(Point(X(v[0]),Y(v[1])).buffer(0.5))
    return unary_union(hs)
G={n:(net_geom(n,0),net_geom(n,1),net_holes(n)) for n in NETS}
rep={}
# 1. shorts: no two nets' channels / holes touch, on either face
short=[]
names=list(NETS)
for a in range(len(names)):
    for b in range(a+1,len(names)):
        A,B=G[names[a]],G[names[b]]
        for la in (0,1):
            if A[la].intersects(B[la]) or A[la].intersects(B[2]) or B[la].intersects(A[2]): short.append((names[a],names[b],'bottom' if la==0 else 'top'))
rep['shorts']=short
# 2. minimum printed wall between different nets (bottom channels + all holes)
allh=[]
for ref,c in C.items():
    for p,(i,j) in c.pins.items():
        k=r.pin[i,j]; allh.append((names[k] if k>=0 else None,Point(X(i),Y(j)).buffer(c.hole/2)))
mw=1e9
for a in range(len(names)):
    for b in range(a+1,len(names)):
        if G[names[a]][0].is_empty or G[names[b]][0].is_empty: continue
        mw=min(mw,G[names[a]][0].distance(G[names[b]][0]))
mh=1e9
for n in names:
    for m,h in allh:
        if m!=n and not G[n][0].is_empty: mh=min(mh,G[n][0].distance(h))
rep['min_wall_channel_channel_mm']=round(mw,3); rep['min_wall_channel_foreign_hole_mm']=round(mh,3)
# 3. rail separation: 5V8 vs logic power / I2C / analog (channels both faces + pins)
sep=1e9; worst=None
for s in SENS:
    for la in (0,1,2):
        for lb in (0,1,2):
            A=G['5V8'][la]; B=G[s][lb]
            if A.is_empty or B.is_empty: continue
            d=A.distance(B)
            if d<sep: sep,worst=d,(s,la,lb)
rep['min_clearance_5V8_to_logic_mm']=round(sep,3); rep['worst_pair']=worst
# 4. connectivity per net (union-find over route nodes)
conn={}
for n in names:
    parent={}
    def f(x):
        while parent.setdefault(x,x)!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    for p in r.paths[n]:
        for a,b in zip(p,p[1:]):
            parent[f(a[1:])]=f(b[1:]) if True else None
    ts=[C[ref].pins[pn] for ref,pn in NETS[n]]
    roots={f(t) for t in ts}
    conn[n]=len(roots)==1
rep['all_nets_connected']=all(conn.values()); rep['unconnected']=[n for n,v in conn.items() if not v]
# rails never share a node
rails={'5V1','5V8','3V3','GND'}
rep['rail_overlap']=[ (a,b) for a in rails for b in rails if a<b and (r.nodes[a]&r.nodes[b])]
json.dump(rep,open(OUT+'/verify.json','w'),indent=1); print(json.dumps(rep,indent=1))
pickle.dump((C,PI,r),open(OUT+'/board.pkl','wb'))
