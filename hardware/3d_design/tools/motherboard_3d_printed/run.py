import sys,random,importlib,time,pickle
from design import *; from router import *
cfg=importlib.import_module(sys.argv[1]).CFG; N=int(sys.argv[2]) if len(sys.argv)>2 else 200
comps=build(cfg)
base=['5V8','5V1','3V3','SDA','SCL','SOIL_A0','AIN1','AIN2','BIN1','BIN2','PAN','TILT','MTR_L1','MTR_L2','MTR_R1','MTR_R2']
best=None; t=time.time()
for trial in range(N):
    o=base[:]; 
    if trial: random.shuffle(o)
    o.append('GND')
    b,f=route_all(comps,NETS,o)
    sc=score(b,f)
    if best is None or sc[0]<best[0][0]: best=(sc,o,f); print(trial,sc,f,flush=True)
print('time',round(time.time()-t,1))
pickle.dump((sys.argv[1],best[1]),open(sys.argv[1]+'_best.pkl','wb'))
