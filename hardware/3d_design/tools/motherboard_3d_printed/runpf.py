import sys,importlib,time,random,pickle
from design import *; from pf import PF
mod=sys.argv[1]; cfg=importlib.import_module(mod).CFG
comps=build(cfg)
order=['5V8','5V1','3V3','SDA','SCL','SOIL_A0','AIN1','AIN2','BIN1','BIN2','PAN','TILT','MTR_L1','MTR_L2','MTR_R1','MTR_R2','GND']
t=time.time(); r=PF(comps,NETS); res=r.run(order,iters=int(sys.argv[2]) if len(sys.argv)>2 else 60,verbose=True)
print(res,r.stats(),'t',round(time.time()-t,1))
pickle.dump(r,open(mod+'_pf.pkl','wb'))
from plot import plot
class B: pass
plot(r,mod+'_pf.png',f'{mod} legal={res[0]} vias,len={r.stats()}')
