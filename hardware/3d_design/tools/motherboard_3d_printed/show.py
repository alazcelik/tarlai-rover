import sys
from design import *; from place import *; from pf import PF
NV={n:{'GND':12,'3V3':45,'5V8':70}.get(n,160) for n in NETS}
JW={n:{'GND':60,'3V3':120,'5V8':150}.get(n,300) for n in NETS}; from plot import plot
from anneal import ORDER
pl=eval(open(sys.argv[1]).read().split('\n#')[0]); C=make(pl); print(valid(C)); C={k:v for k,v in C.items() if not k.startswith('_')}
r=PF(C,NETS,via_cost=90,top_cost=6,net_via=NV); res=r.run(ORDER,iters=60)
if res[0]: r.cleanup(JW); print('conflicts after cleanup',len(r.conflicts()))
print(res,r.stats()); plot(r,sys.argv[2],f'{sys.argv[1]} {res[0]} vias/len {r.stats()}')
for n,v in r.vias.items():
    if v: print(n,sorted(v))
