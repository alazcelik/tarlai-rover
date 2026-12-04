"""PathFinder negotiated-congestion router for printed wire channels (bottom) + top jumpers."""
import heapq, math, numpy as np
from design import *
SEP=5.5/P
D4=[(1,0),(-1,0),(0,1),(0,-1)]
class PF:
    def __init__(s,comps,nets,via_cost=25.0,top_cost=4.0,turn=0.3,allow_top=True,net_via=None):
        s.comps,s.nets=comps,nets; s.names=list(nets); s.id={n:k for k,n in enumerate(s.names)}
        s.via_cost,s.top_cost,s.turn,s.allow_top=via_cost,top_cost,turn,allow_top; s.net_via=net_via or {}
        s.ok=np.zeros((2,NI,NJ),bool)
        for i in range(NI):
            for j in range(NJ):
                x,y=X(i),Y(j)
                if min(x,BW-x,y,BH-y)<1.95: continue
                dm=min(math.hypot(x-a,y-b) for a,b in MOUNT)
                s.ok[0,i,j]=dm>=4.6; s.ok[1,i,j]=dm>=3.6
        if not allow_top: s.ok[1]=False
        for c in comps.values():
            for (x0,y0,x1,y1) in getattr(c,'topkeep',[]):
                for i in range(NI):
                    for j in range(NJ):
                        if x0-0.75<X(i)<x1+0.75 and y0-0.75<Y(j)<y1+0.75: s.ok[1,i,j]=False
        s.pin=-np.ones((NI,NJ),int); s.term={}
        for n,pl in nets.items():
            s.term[n]=[]
            for ref,p in pl:
                ij=comps[ref].pins[p]
                assert s.pin[ij] in(-1,s.id[n]),(ref,p)
                s.pin[ij]=s.id[n]; s.term[n].append(ij)
        for c in comps.values():
            for ij in c.pins.values():
                if s.pin[ij]==-1: s.pin[ij]=-2
        s.cls={n:('A' if n in ACT else 'S' if n in SENS else 'N') for n in s.names}
        r=int(math.ceil(SEP)); s.disk=[(a,b) for a in range(-r,r+1) for b in range(-r,r+1) if math.hypot(a,b)<SEP]
        s.cnt=np.zeros((2,NI,NJ)); s.hist=np.zeros((2,NI,NJ))
        s.near={'A':np.zeros((NI,NJ)),'S':np.zeros((NI,NJ))}
        s.nodes={n:set() for n in s.names}; s.paths={n:[] for n in s.names}; s.vias={n:set() for n in s.names}
        s.pf=0.5
        # fixed pins contribute to separation halos permanently
        s.pinnear={'A':np.zeros((NI,NJ)),'S':np.zeros((NI,NJ))}
        for n in s.names:
            c=s.cls[n]
            if c=='N': continue
            for ij in s.term[n]: s._halo(s.pinnear[c],ij,1)
    def _halo(s,arr,ij,v):
        i,j=ij
        for a,b in s.disk:
            p,q=i+a,j+b
            if 0<=p<NI and 0<=q<NJ: arr[p,q]+=v
    def _apply(s,n,sign):
        c=s.cls[n]
        for (L,i,j) in s.nodes[n]:
            s.cnt[L,i,j]+=sign
            if c!='N' and s.pin[i,j]!=s.id[n]: s._halo(s.near[c],(i,j),sign)
    def nodecost(s,n,k,L,i,j):
        if not(0<=i<NI and 0<=j<NJ) or not s.ok[L,i,j]: return None
        p=s.pin[i,j]
        if p!=-1 and p!=k: return None
        if L==1 and p!=-1: return None
        c=(1.0 if L==0 else s.top_cost)
        other=s.cnt[L,i,j]
        c+=s.hist[L,i,j]+s.pf*other*(1+s.hist[L,i,j])*4
        cl=s.cls[n]
        if cl in('A','S'):
            opp='S' if cl=='A' else 'A'
            v=s.near[opp][i,j]+s.pinnear[opp][i,j]
            if s.pinnear[opp][i,j]>0 and p!=k: return None     # never hug a fixed pin of the other class
            c+=v*(2+s.pf*6)
        return c
    def route_net(s,n):
        k=s.id[n]; ts=list(s.term[n]); tree={(0,)+ts[0]}; left=ts[1:]; paths=[]
        while left:
            left.sort(key=lambda t:min(abs(t[0]-a[1])+abs(t[1]-a[2]) for a in tree))
            t=left.pop(0)
            if (0,)+t in tree: continue
            p=s.astar(n,k,t,tree)
            if p is None: return None
            paths.append(p); tree.update(p)
        return paths,tree
    def astar(s,n,k,src,tree):
        start=(0,src[0],src[1],-1); dist={start:0.0}; prev={}; pq=[(0.0,start)]; goal=None
        while pq:
            d,st=heapq.heappop(pq)
            if d>dist[st]: continue
            L,i,j,dr=st
            if L==0 and (0,i,j) in tree and st!=start: goal=st; break
            for di,(a,b) in enumerate(D4):
                c=s.nodecost(n,k,L,i+a,j+b)
                if c is None: continue
                c+= s.turn if dr not in(-1,di) else 0
                st2=(L,i+a,j+b,di); nd=d+c
                if nd<dist.get(st2,1e18): dist[st2]=nd; prev[st2]=st; heapq.heappush(pq,(nd,st2))
            if s.allow_top and s.pin[i,j]==-1 and s.net_via.get(n,s.via_cost)<1e8:
                c=s.nodecost(n,k,1-L,i,j)
                if c is not None:
                    st2=(1-L,i,j,-1); nd=d+c+s.net_via.get(n,s.via_cost)
                    if nd<dist.get(st2,1e18): dist[st2]=nd; prev[st2]=st; heapq.heappush(pq,(nd,st2))
        if goal is None: return None
        out=[]; st=goal
        while True:
            out.append(st[:3])
            if st==start: break
            st=prev[st]
        return out[::-1]
    def conflicts(s):
        bad=set()
        for L in (0,1):
            for i,j in zip(*np.where(s.cnt[L]>1)): bad.add((L,i,j))
        for n in s.names:
            c=s.cls[n]
            if c=='N': continue
            opp='S' if c=='A' else 'A'
            for (L,i,j) in s.nodes[n]:
                if s.pin[i,j]==s.id[n] and s.near[opp][i,j]==0: continue
                if s.near[opp][i,j]>0 or (s.pinnear[opp][i,j]>0 and s.pin[i,j]!=s.id[n]): bad.add((L,i,j))
        # a via must not sit where another net runs on either layer
        for n in s.names:
            for v in s.vias[n]:
                for L in (0,1):
                    if s.cnt[L][v]>1: bad.add((L,)+v)
        return bad
    def run(s,order,iters=80,verbose=False):
        for it in range(iters):
            for n in order:
                s._apply(n,-1); s.nodes[n]=set()
                r=s.route_net(n)
                if r is None: return False,it,n
                paths,tree=r; s.paths[n]=paths
                s.vias[n]={(a[1],a[2]) for p in paths for a,b in zip(p,p[1:]) if a[0]!=b[0]}
                nodes=set(tree)|{(L,)+v for v in s.vias[n] for L in (0,1)}
                s.nodes[n]=nodes; s._apply(n,+1)
            bad=s.conflicts()
            if verbose: print('iter',it,'conflicts',len(bad),'vias',sum(len(v) for v in s.vias.values()))
            if not bad: return True,it,None
            for (L,i,j) in bad: s.hist[L,i,j]+=1.0
            s.pf*=1.6
        s.last_conf=len(bad)
        return False,iters,'conflicts'
    def stats(s):
        nv=sum(len(v) for v in s.vias.values()); ln=sum(len(p)-1 for ps in s.paths.values() for p in ps)
        return nv,ln

def _strict_cost(s,n,k,L,i,j):
    if not(0<=i<NI and 0<=j<NJ) or not s.ok[L,i,j]: return None
    p=s.pin[i,j]
    if p!=-1 and p!=k: return None
    if L==1 and p!=-1: return None
    if s.cnt[L,i,j]>0: return None
    if (1-L,i,j) in s._viablock: return None
    cl=s.cls[n]
    if cl in('A','S'):
        opp='S' if cl=='A' else 'A'
        if s.near[opp][i,j]>0 or (s.pinnear[opp][i,j]>0 and p!=k): return None
    return 1.0 if L==0 else s.top_cost
def strict_route(s,n,via):
    """route net n against fixed others; via = jumper cost or None (forbidden)"""
    k=s.id[n]; save=(s.nodecost,s.net_via.get(n))
    s._viablock={(L,)+v for m in s.names if m!=n for v in s.vias[m] for L in (0,1)}
    s.nodecost=lambda n_,k_,L,i,j: _strict_cost(s,n_,k_,L,i,j)
    s.net_via[n]=via if via is not None else 1e9
    try: r=s.route_net(n)
    finally:
        s.nodecost=save[0]
        if save[1] is None: s.net_via.pop(n,None)
        else: s.net_via[n]=save[1]
    return r
def _install(s,n,r):
    paths,tree=r; s.paths[n]=paths
    s.vias[n]={(a[1],a[2]) for p in paths for a,b in zip(p,p[1:]) if a[0]!=b[0]}
    s.nodes[n]=set(tree)|{(L,)+v for v in s.vias[n] for L in (0,1)}; s._apply(n,+1)
def _remove(s,n):
    s._apply(n,-1); old=(s.paths[n],s.vias[n],s.nodes[n]); s.nodes[n]=set(); s.paths[n]=[]; s.vias[n]=set(); return old
def _restore(s,n,old):
    s.paths[n],s.vias[n],s.nodes[n]=old; s._apply(n,+1)
def cleanup(s,weights,gnd='GND',rounds=4):
    for _ in range(rounds):
        changed=False
        for n in sorted([m for m in s.names if s.vias[m] and m!=gnd],key=lambda m:-weights[m]):
            old=_remove(s,n)
            r=strict_route(s,n,None)
            if r: _install(s,n,r); changed=True; continue
            # let ground give way: rip GND too, route n without jumpers, then GND with jumpers
            og=_remove(s,gnd)
            r=strict_route(s,n,None)
            if r:
                _install(s,n,r); rg=strict_route(s,gnd,12.0)
                if rg: _install(s,gnd,rg); changed=True; continue
                _remove(s,n)
            _restore(s,gnd,og); _restore(s,n,old)
        # try to shorten GND jumpers
        old=_remove(s,gnd); rg=strict_route(s,gnd,12.0)
        if rg and len(rg[0])>0:
            nv=len({(a[1],a[2]) for p in rg[0] for a,b in zip(p,p[1:]) if a[0]!=b[0]})
            if nv<=len(old[1]): _install(s,gnd,rg)
            else: _restore(s,gnd,old)
        else: _restore(s,gnd,old)
        if not changed: break
    return s
PF.cleanup=cleanup

def _w(s,weights,n): return weights[n]*len(s.vias[n])/2
def _try(s,weights,group,order,vias):
    """rip up nets in group, reroute in 'order' with given via costs; keep if weighted jumpers + length/50 improves"""
    before=sum(_w(s,weights,n) for n in group)+sum(len(p) for n in group for p in s.paths[n])/50
    group=list(dict.fromkeys(group)); order=list(dict.fromkeys(order))
    olds={n:_remove(s,n) for n in group}
    ok=True
    for n in order:
        r=strict_route(s,n,vias[n])
        if not r: ok=False; break
        _install(s,n,r)
    if ok:
        ok=all(len(s.term[n])<2 or s.paths[n] for n in group)
    if ok:
        after=sum(_w(s,weights,n) for n in group)+sum(len(p) for n in group for p in s.paths[n])/50
        if after<before-1e-6: return True
    for n in order:
        if s.nodes[n]: _remove(s,n)
    for n in group: _restore(s,n,olds[n])
    return False
def cleanup2(s,weights,rounds=3):
    import itertools
    vc={n:weights[n]*0.5 for n in s.names}       # per-hole cost in strict mode
    for _ in range(rounds):
        changed=False
        withv=[n for n in s.names if s.vias[n]]
        for n in sorted(withv,key=lambda m:-weights[m]):
            if not s.vias[n]: continue
            if _try(s,weights,[n],[n],vc): changed=True; continue
            if n!='GND' and _try(s,weights,[n,'GND'],[n,'GND'],vc): changed=True; continue
            # pair with each other net that shares the neighbourhood
            for m in s.names:
                if m in(n,'GND'): continue
                if n=='GND':
                    if _try(s,weights,[n,m],[m,n],vc): changed=True; break
                    continue
                if _try(s,weights,[n,m],[n,m],vc) or _try(s,weights,[n,m,'GND'],[n,m,'GND'],vc): changed=True; break
        if not changed: break
    return s
PF.cleanup2=cleanup2
