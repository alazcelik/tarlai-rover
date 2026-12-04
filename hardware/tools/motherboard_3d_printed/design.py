"""TarlAI Rover Motherboard v1.0 - components, netlist and placement (2.54 mm grid)."""
P=2.54; GX0=0.59; GY0=0.75; NI=34; NJ=26
BW,BH,BT=85.0,65.0,3.0
MOUNT=[(4,4),(81,4),(4,61),(81,61)]
def X(i): return round(GX0+P*i,3)
def Y(j): return round(GY0+P*j,3)

class Comp:
    def __init__(s,ref,desc,pins,body=None,hole=1.0,tall=True,label=None,label_at=None):
        s.ref,s.desc,s.pins,s.body,s.hole,s.tall=ref,desc,pins,body,hole,tall
        s.label=label or ref; s.label_at=label_at
def row(i,j,di,dj,names):
    return {n:(i+k*di,j+k*dj) for k,n in enumerate(names) if n}

def build(cfg):
    C={}
    # J1: Pi header, pin1 at (cfg J1 i1, odd row j_odd); odd row toward the Pi body
    i1,jo,je=cfg['J1']
    pins={}
    for k in range(1,21):
        pins[str(2*k-1)]=(i1-(k-1),jo); pins[str(2*k)]=(i1-(k-1),je)
    C['J1']=Comp('J1','2x20 Raspberry Pi GPIO header',pins,tall=False,label='J1 PI')
    for ref,(desc,names,i,j,di,dj,hole) in cfg['parts'].items():
        C[ref]=Comp(ref,desc,row(i,j,di,dj,names),hole=hole)
    for ref,(desc,(a,b),hole) in cfg.get('dual',{}).items():
        pins={}; pins.update(row(*a)); pins.update(row(*b)); C[ref]=Comp(ref,desc,pins,hole=hole)
    return C

NETS={
 '5V1':  [('TB1','+'),('J1','2'),('J1','4')],
 '5V8':  [('TB2','+'),('U1','VM'),('SERVO1','V+'),('SERVO2','V+')],
 '3V3':  [('J1','1'),('J1','17'),('U2','VDD'),('SOIL1','VCC'),('U1','EEP')],
 'GND':  [('TB1','-'),('TB2','-')]+[('J1',p) for p in ['6','9','14','20','30','34','39']]+
         [('U1','GND'),('U2','GND'),('U2','ADDR'),('SERVO1','GND'),('SERVO2','GND'),('SOIL1','GND')],
 'SDA':  [('J1','3'),('U2','SDA')],
 'SCL':  [('J1','5'),('U2','SCL')],
 'SOIL_A0':[('SOIL1','AOUT'),('U2','A0')],
 'PAN':  [('J1','32'),('SERVO1','SIG')],
 'TILT': [('J1','33'),('SERVO2','SIG')],
 'AIN1': [('J1','16'),('U1','AIN1')],
 'AIN2': [('J1','18'),('U1','AIN2')],
 'BIN1': [('J1','13'),('U1','BIN1')],
 'BIN2': [('J1','15'),('U1','BIN2')],
 'MTR_L1':[('U1','AOUT1'),('TB3','1')],
 'MTR_L2':[('U1','AOUT2'),('TB3','2')],
 'MTR_R1':[('U1','BOUT1'),('TB4','1')],
 'MTR_R2':[('U1','BOUT2'),('TB4','2')],
}
ACT={'5V8'}                                   # high-current actuator rail
SENS={'5V1','3V3','SDA','SCL','SOIL_A0'}      # logic power + I2C + analog : >=4 mm from ACT
