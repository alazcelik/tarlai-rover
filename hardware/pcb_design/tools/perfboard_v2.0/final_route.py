exec(open('route3.py').read())
import json
_b=json.load(open('best.json'))
assert build(_b['o'],[tuple(x) for x in _b['g']])
# names for auto wires
def pinlabel(xy):
    if xy not in ALLPINS: return None
    p,pn=ALLPINS[xy]
    if p=='J1':
        k=int(pn); return f"Pi pin {k} ({J1FUNC.get(k,'')})"
    return {'U1':'TB6612 ','U2':'ADS1115 ','BUCK_P':'MP1584 Pi ','BUCK_S':'MP1584 servo ','S1':'Servo 1 ','S2':'Servo 2 ','S3':'Servo 3 ',
            'SOIL':'Soil ','C1':'C1 ','C2':'C2 ','BAT':'Battery ','MOT':'Motor wire '}[p]+pn.replace('GND1','GND').replace('GND2','GND').replace('GND3','GND')
for x in W:
    if x['frm'] is None: x['frm']=pinlabel(x['pts'][0]); x['to']=pinlabel(x['pts'][-1])
# renumber: power/gnd first, then 3V3, then signals in board order
rank={'GND':0,'BAT+':1,'5V_PI':2,'5V_SERVO':3,'MOT_L1':4,'MOT_L2':4,'MOT_R2':4,'MOT_R1':4,'3V3':5}
W.sort(key=lambda x:(rank.get(x['net'],6), x['pts'][0][0] if x['net'] not in rank else 0))
for i,x in enumerate(W): x['id']=i+1
for x in W:
    if x['net']=='GND' and x['id']<=4: x['kind']='pwr'
    if x['net'] in ('BAT+','5V_SERVO','5V_PI') and x['kind']=='sig': x['kind']='pwr'
