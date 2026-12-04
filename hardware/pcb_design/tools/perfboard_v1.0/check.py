from layout import *
import itertools, math
EXPECT={
 'BAT+':[('BAT','+'),('BUCK_S','IN+'),('BUCK_P','IN+'),('U1','VM'),('C1','+')],
 'GND':[('BAT','-'),('J1','6'),('J1','14'),('J1','20'),('J1','30'),('J1','34'),('BUCK_S','OUT-'),('BUCK_P','IN-'),('U1','GND1'),('U1','GND2'),('U1','GND3'),
        ('U2','GND'),('U2','ADDR'),('S1','-'),('S2','-'),('S3','-'),('SOIL','GND'),('C1','-'),('C2','-')],
 '5V_PI':[('BUCK_P','OUT+'),('J1','2'),('J1','4')],
 '5V_SERVO':[('BUCK_S','OUT+'),('S1','+'),('S2','+'),('S3','+'),('C2','+')],
 '3V3':[('J1','1'),('J1','17'),('U2','VDD'),('U1','VCC'),('U1','STBY'),('U1','PWMA'),('U1','PWMB')],
 'AIN1':[('J1','16'),('U1','AIN1')],'AIN2':[('J1','18'),('U1','AIN2')],'BIN1':[('J1','13'),('U1','BIN1')],'BIN2':[('J1','15'),('U1','BIN2')],
 'PAN':[('J1','32'),('S1','S')],'TILT':[('J1','33'),('S2','S')],'SERVO3':[('J1','12'),('S3','S')],
 'SDA':[('J1','3'),('U2','SDA')],'SCL':[('J1','5'),('U2','SCL')],'SOIL_PWR':[('J1','11'),('SOIL','VCC')],'SOIL_A0':[('SOIL','AO'),('U2','A0')],
 'MOTOR_L1':[('U1','AO1'),('MOT','L1')],'MOTOR_L2':[('U1','AO2'),('MOT','L2')],'MOTOR_R1':[('U1','BO1'),('MOT','R1')],'MOTOR_R2':[('U1','BO2'),('MOT','R2')],
}
# internal module connections (GND pins of TB6612 are joined on the module; MP1584 IN-/OUT- are joined on the module)
INTERNAL=[(('U1','GND1'),('U1','GND2')),(('U1','GND2'),('U1','GND3')),(('J1','1'),('J1','17'))]   # joined on the TB6612 module / on the Pi
pin_at={}
for p,d in PARTS.items():
    for pn,xy in d['pins'].items(): pin_at[xy]=(p,pn)
def on_seg(pt,a,b,eps=1e-6):
    (x,y),(x1,y1),(x2,y2)=pt,a,b
    cross=(x2-x1)*(y-y1)-(y2-y1)*(x-x1)
    if abs(cross)>eps: return False
    return min(x1,x2)-eps<=x<=max(x1,x2)+eps and min(y1,y2)-eps<=y<=max(y1,y2)+eps
problems=[]
for net,need in EXPECT.items():
    ws=[x for x in W if x['net']==net]
    # nodes: wire indices; connect wires whose endpoint lies on another wire of the same net
    par=list(range(len(ws)))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for i,a in enumerate(ws):
        for j,b in enumerate(ws):
            if i==j: continue
            for ep in (a['pts'][0],a['pts'][-1]):
                if any(on_seg(ep,p,q) for p,q in zip(b['pts'],b['pts'][1:])): par[f(i)]=f(j)
    comp={}
    for (p,pn) in need:
        xy=PARTS[p]['pins'][pn]
        hit=[i for i,x in enumerate(ws) if xy in (tuple(x['pts'][0]),tuple(x['pts'][-1])) or any(on_seg(xy,p_,q_) for p_,q_ in zip(x['pts'],x['pts'][1:]))]
        if not hit:
            if any((p,pn) in pair for pair in INTERNAL): comp[(p,pn)]='internal'; continue
            problems.append(f'{net}: {p}.{pn} not wired'); continue
        comp[(p,pn)]=f(hit[0])
    for a_,b_ in INTERNAL:
        if a_ in comp and b_ in comp and comp[a_]!='internal' and comp[b_]!='internal': par[f(comp[a_])]=f(comp[b_])
    comp={k:(f(v) if v!='internal' else v) for k,v in comp.items()}
    roots={v for v in comp.values() if v!='internal'}
    if len(roots)>1: problems.append(f'{net}: split into {len(roots)} groups {comp}')
    # wire passing through a pin of another net
    for x in ws:
        for a,b in zip(x['pts'],x['pts'][1:]):
            for xy,(p,pn) in pin_at.items():
                if on_seg(xy,a,b) and (p,pn) not in need and xy not in (tuple(a),tuple(b)):
                    problems.append(f"wire {x['id']} ({net}) runs over {p}.{pn} at {name(*xy)}")
print('\n'.join(problems) if problems else 'netlist OK: every expected pin connected, no wire over a foreign pin')
