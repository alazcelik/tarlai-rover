import heapq, math, random, numpy as np
from design import *
SEP=5.5/P            # 4.0 mm edge clearance + 1.5 mm channel width -> centre spacing in grid units
DIRS=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
class Board:
    def __init__(s,comps,nets,via_cost=18,top_cost=3.0,turn=0.25):
        s.comps,s.nets=comps,nets; s.via_cost,s.top_cost,s.turn=via_cost,top_cost,turn
        s.netid={n:k for k,n in enumerate(nets)}
        s.occ=-np.ones((2,NI,NJ),int)       # layer 0 = bottom channels, 1 = top jumper grooves
        s.pin=-np.ones((NI,NJ),int)
        s.ok=np.zeros((2,NI,NJ),bool)
        for i in range(NI):
            for j in range(NJ):
                x,y=X(i),Y(j)
                if min(x,BW-x,y,BH-y)<1.95: continue
                dm=min(math.hypot(x-a,y-b) for a,b in MOUNT)
                s.ok[0,i,j]=dm>=4.6           # standoff boss r3.5 + half channel + wall
                s.ok[1,i,j]=dm>=3.6           # screw head on top
        s.term={}
        for n,plist in nets.items():
            s.term[n]=[]
            for ref,p in plist:
                ij=comps[ref].pins[p]
                if s.pin[ij]!=-1 and s.pin[ij]!=s.netid[n]: raise ValueError(f'pin clash {ref}.{p}')
                s.pin[ij]=s.netid[n]; s.term[n].append(ij)
        # unused pins still block channels
        s.block=np.zeros((NI,NJ),bool)
        for c in comps.values():
            for ij in c.pins.values():
                s.block[ij]=True
                if s.pin[ij]==-1: s.pin[ij]=-2   # no-connect pin
        s.diag={}      # (i,j,i2,j2) -> net  (bottom diagonals)
        s.corner=-np.ones((NI,NJ),int)  # node passed by a diagonal of net k (1.8 mm away)
        s.paths={n:[] for n in nets}; s.vias={n:[] for n in nets}
        s.cls={n:('A' if n in ACT else 'S' if n in SENS else 'N') for n in nets}
        s.near={'A':np.zeros((NI,NJ),bool),'S':np.zeros((NI,NJ),bool)}
        for n,ts in s.term.items():
            for ij in ts: s._mark_near(n,ij)
    def _mark_near(s,n,ij):
        c=s.cls[n]
        if c=='N': return
        i,j=ij; r=int(math.ceil(SEP))
        for a in range(max(0,i-r),min(NI,i+r+1)):
            for b in range(max(0,j-r),min(NJ,j+r+1)):
                if math.hypot(a-i,b-j)<SEP: s.near[c][a,b]=True
    def free(s,L,ij,k,n):
        i,j=ij
        if not(0<=i<NI and 0<=j<NJ) or not s.ok[L,i,j]: return False
        o=s.occ[L,i,j]
        if o!=-1 and o!=k: return False
        p=s.pin[i,j]
        if p!=-1 and p!=k: return False          # other net's pin / NC pin
        if L==1 and p!=-1: return False          # top grooves never land on component pins
        if s.corner[i,j]!=-1 and s.corner[i,j]!=k: return False
        c=s.cls[n]
        if c=='A' and s.near['S'][i,j]: return False
        if c=='S' and s.near['A'][i,j]: return False
        return True
    def route_net(s,n):
        k=s.netid[n]; ts=list(s.term[n]); tree={(0,)+ts[0]}; left=ts[1:]
        while left:
            # nearest terminal to tree
            left.sort(key=lambda t:min(math.hypot(t[0]-a[1],t[1]-a[2]) for a in tree))
            t=left.pop(0)
            if (0,)+t in tree: continue
            path=s.astar(n,k,t,tree)
            if path is None: return False
            s.commit(n,k,path); tree.update(path)
        return True
    def astar(s,n,k,src,tree):
        start=(0,src[0],src[1],-1)
        dist={start:0.0}; prev={}; pq=[(0.0,start)]
        goal=None
        while pq:
            d,st=heapq.heappop(pq)
            if d>dist.get(st,1e18): continue
            L,i,j,dr=st
            if L==0 and (L,i,j) in tree and st!=start: goal=st; break
            nb=[]
            if L==0:
                for di,(a,b) in enumerate(DIRS):
                    q=(i+a,j+b)
                    if not s.free(0,q,k,n): continue
                    c=1.0
                    if a and b:
                        c=1.414
                        if not(s.free(0,(i+a,j),k,n) and s.free(0,(i,j+b),k,n)): continue
                        if s.diag.get((i+a,j,i,j+b),k)!=k or s.diag.get((i,j+b,i+a,j),k)!=k: continue
                        if s.pin[i+a,j]>=0 and s.pin[i+a,j]!=k: continue
                        if s.pin[i,j+b]>=0 and s.pin[i,j+b]!=k: continue
                    nb.append(((0,q[0],q[1],di),c+(s.turn if dr not in(-1,di) else 0)))
            else:
                for di,(a,b) in enumerate(DIRS[:4]):
                    q=(i+a,j+b)
                    if not s.free(1,q,k,n): continue
                    nb.append(((1,q[0],q[1],di),s.top_cost+(s.turn if dr not in(-1,di) else 0)))
            # layer change (jumper hole) at a free, non-pin node
            if s.pin[i,j]==-1 and s.free(1-L,(i,j),k,n) and s.free(L,(i,j),k,n):
                nb.append(((1-L,i,j,-1),s.via_cost))
            for st2,c in nb:
                nd=d+c
                if nd<dist.get(st2,1e18): dist[st2]=nd; prev[st2]=st; heapq.heappush(pq,(nd,st2))
        if goal is None: return None
        out=[]; st=goal
        while True:
            out.append(st[:3])
            if st==start: break
            st=prev[st]
        return out[::-1]
    def commit(s,n,k,path):
        s.paths[n].append(path)
        for a,b in zip(path,path[1:]):
            if a[0]!=b[0]: s.vias[n].append(a[1:]); continue
            if a[0]==0 and a[1]!=b[1] and a[2]!=b[2]:
                s.diag[(a[1],a[2],b[1],b[2])]=k; s.diag[(b[1],b[2],a[1],a[2])]=k
                s.corner[b[1],a[2]]=k; s.corner[a[1],b[2]]=k
        for L,i,j in path:
            s.occ[L,i,j]=k; s._mark_near(n,(i,j))
        for v in s.vias[n]:
            s.occ[0][v]=k; s.occ[1][v]=k
def route_all(comps,nets,order,**kw):
    b=Board(comps,nets,**kw); failed=[]
    for n in order:
        if not b.route_net(n): failed.append(n)
    return b,failed
def score(b,failed):
    nv=sum(len(set(v)) for v in b.vias.values())
    ln=sum(len(p) for ps in b.paths.values() for p in ps)
    return 10000*len(failed)+100*nv+ln, nv, ln
