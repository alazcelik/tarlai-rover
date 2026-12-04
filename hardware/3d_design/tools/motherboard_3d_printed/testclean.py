import sys,time
from design import *; from place import *; from pf import PF
from anneal import ORDER,NV,JW
pl=eval(open(sys.argv[1]).read().split('\n#')[0]); C=make(pl); C={k:v for k,v in C.items() if not k.startswith('_')}
r=PF(C,NETS,via_cost=90,top_cost=6,net_via=NV); print(r.run(ORDER,iters=60)[0])
r.cleanup(JW); print('after cleanup',{n:len(v)//2 for n,v in r.vias.items() if v})
t=time.time(); r.cleanup2(JW); print('after cleanup2',{n:len(v)//2 for n,v in r.vias.items() if v},'conf',len(r.conflicts()),round(time.time()-t,1),'s')
