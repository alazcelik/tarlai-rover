import sys,random,math,pickle,time,copy
from design import *; from place import *; from pf import PF
NV={n:{'GND':12,'3V3':45,'5V8':70}.get(n,160) for n in NETS}
JW={n:{'GND':60,'3V3':120,'5V8':150}.get(n,300) for n in NETS}
ORDER=['5V8','5V1','3V3','SDA','SCL','SOIL_A0','AIN1','AIN2','BIN1','BIN2','PAN','TILT','MTR_L1','MTR_L2','MTR_R1','MTR_R2','GND']
def evaluate(pl,iters=45):
    C=make(pl); ok,why=valid(C)
    if not ok: return None,why
    C={k:v for k,v in C.items() if not k.startswith('_')}
    r=PF(C,NETS,via_cost=90,top_cost=6,net_via=NV)
    res=r.run(ORDER,iters=iters)
    if res[0]: r.cleanup(JW); assert not r.conflicts()
    nv,ln=r.stats()
    if not res[0]: return 4000+60*getattr(r,'last_conf',50)+ln+soft(C),r
    return sum(JW[n]*len(v)/2 for n,v in r.vias.items())+ln+soft(C),r      # each jumper = 2 holes
if __name__=="__main__":
    seed=int(sys.argv[1]); random.seed(seed); T0=float(sys.argv[3]) if len(sys.argv)>3 else 60
    pl=dict(eval(open(sys.argv[2]).read()))
    cur,r=evaluate(pl); assert cur is not None,r
    best=(cur,copy.deepcopy(pl)); N=int(sys.argv[4]) if len(sys.argv)>4 else 300
    t=time.time()
    keys=[k for k in pl if not k.startswith('_')]
    for it in range(N):
        T=T0*(1-it/N)+1
        p2=copy.deepcopy(pl)
        if random.random()<0.04:
            p2['_J1']=(random.randint(3,23),0,0)
        else:
            ref=random.choice(keys); i,j,rr=p2[ref]; m=random.random()
            if m<0.6:
                s_=random.choice([1,1,2,3,5]); i+=random.randint(-s_,s_); j+=random.randint(-s_,s_); p2[ref]=(i,j,rr)
            elif m<0.85: p2[ref]=(i,j,(rr+random.choice([1,2,3]))%4)
            else:
                o=random.choice(keys); p2[ref],p2[o]=p2[o],p2[ref]
        sc,rr2=evaluate(p2)
        if sc is None: continue
        if sc<cur or random.random()<math.exp((cur-sc)/T):
            pl,cur=p2,sc
            if sc<best[0]:
                best=(sc,copy.deepcopy(p2)); print(it,round(sc,1),rr2.stats(),{n:len(v)//2 for n,v in rr2.vias.items() if v},round(time.time()-t),flush=True)
                open(f'best_{seed}.txt','w').write(repr(best[1])+'\n#'+str(sc))
    print('done',best[0])
