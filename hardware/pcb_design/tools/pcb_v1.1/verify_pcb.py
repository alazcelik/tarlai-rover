"""Independent check of the routed PCB against the robot's functional wiring (v1.1: battery XT60 replaced by 2 pads, battery divider R1/R2/C3 on ADS1115 A1)."""
import pcbnew, sys
b=pcbnew.LoadBoard(sys.argv[1] if len(sys.argv)>1 else 'tarlai_routed.kicad_pcb')
# what each pad IS (typed from the module pinouts, not from build.py)
TB=['VM','VCC','GND','AO1','AO2','BO2','BO1','GND','PWMA','AIN2','AIN1','STBY','BIN1','BIN2','PWMB','GND']
ADS=['A3','A2','A1','A0','ALRT','ADDR','SDA','SCL','GND','VDD']
BUCK=['IN+','IN-','OUT+','OUT-']
def fn(ref,pad):
    if ref=='J1': return f'Pi pin {pad}'
    if ref=='U1': return 'TB6612 '+TB[int(pad)-1]
    if ref=='U2': return 'ADS1115 '+ADS[int(pad)-1]
    if ref=='U3': return 'Buck-Pi '+BUCK[int(pad)-1]
    if ref=='U4': return 'Buck-Servo '+BUCK[int(pad)-1]
    if ref in('C1','C2'): return ref+(' +' if pad=='1' else ' -')
    if ref in('J3','J4','J5'): return {'J3':'Servo PAN ','J4':'Servo TILT ','J5':'Servo LIFT '}[ref]+['-','+','S'][int(pad)-1]
    if ref=='J2': return 'Soil '+['VCC','GND','DO','AO'][int(pad)-1]
    if ref=='J6': return 'Battery pad '+('-' if pad=='1' else '+')
    if ref in('R1','R2','C3'): return f'{ref} pad{pad}'
    if ref=='J7': return 'Motor-left XT60 pad'+pad
    if ref=='J8': return 'Motor-right XT60 pad'+pad
    return None
pads={}
for f in b.GetFootprints():
    for p in f.Pads():
        if not p.GetNumber(): continue
        name=fn(f.GetReference(),p.GetNumber())
        if name: pads[name]=p.GetNetname()
groups={}
for k,n in pads.items():
    if n: groups.setdefault(n,set()).add(k)
PIGND=[f'Pi pin {k}' for k in (6,9,14,20,25,30,34,39)]
EXPECT=[
 {'Battery pad +','TB6612 VM','Buck-Pi IN+','Buck-Servo IN+','C1 +','R1 pad2'},
 {'Battery pad -',*PIGND,'TB6612 GND','Buck-Pi IN-','Buck-Pi OUT-','Buck-Servo IN-','Buck-Servo OUT-','ADS1115 GND','ADS1115 ADDR',
  'Servo PAN -','Servo TILT -','Servo LIFT -','Soil GND','C1 -','C2 -','R2 pad2','C3 pad2'},
 {'Buck-Pi OUT+','Pi pin 2','Pi pin 4'},
 {'Buck-Servo OUT+','Servo PAN +','Servo TILT +','Servo LIFT +','C2 +'},
 {'Pi pin 1','Pi pin 17','TB6612 VCC','TB6612 STBY','TB6612 PWMA','TB6612 PWMB','ADS1115 VDD'},
 {'Pi pin 3','ADS1115 SDA'},{'Pi pin 5','ADS1115 SCL'},
 {'Pi pin 16','TB6612 AIN1'},{'Pi pin 18','TB6612 AIN2'},{'Pi pin 12','TB6612 BIN1'},{'Pi pin 22','TB6612 BIN2'},
 {'Pi pin 32','Servo PAN S'},{'Pi pin 38','Servo TILT S'},{'Pi pin 36','Servo LIFT S'},
 {'Pi pin 40','Soil VCC'},{'Soil AO','ADS1115 A0'},
 {'ADS1115 A1','R1 pad1','R2 pad1','C3 pad1'},   # battery divider: A1 = BAT+ / 3.2
]
# motor terminals: each XT60 pad pairs with exactly one TB output of its channel (polarity only sets direction)
mot={frozenset(g) for g in groups.values() if any('XT60 pad' in x for x in g)}
ok_mot = mot=={frozenset({'TB6612 AO1','Motor-left XT60 pad2'}),frozenset({'TB6612 AO2','Motor-left XT60 pad1'}),
               frozenset({'TB6612 BO1','Motor-right XT60 pad1'}),frozenset({'TB6612 BO2','Motor-right XT60 pad2'})}
prob=[]
got={frozenset(g) for g in groups.values() if not any('XT60 pad' in x for x in g)}
for e in EXPECT:
    if frozenset(e) not in got:
        close=[g for g in got if g & e]
        prob.append(f'expected net {sorted(e)} but board has {[sorted(g) for g in close]}')
extra=[sorted(g) for g in got if g not in {frozenset(e) for e in EXPECT}]
if extra: prob.append(f'unexpected nets {extra}')
if not ok_mot: prob.append(f'motor connectors wrong: {mot}')
nc=[k for k,n in pads.items() if not n]
print('pads checked:',len(pads),'| nets:',len(groups),'| motor connectors ok:',ok_mot)
print('pads with no connection (by design):',sorted(nc,key=lambda s:(s.split()[0],len(s),s)))
print('PROBLEMS:\n'+'\n'.join(prob) if prob else 'NO PROBLEMS FOUND')
