"""Independent check. Uses ONLY: the delivered CSV wire list, the hole positions typed again by hand from the
build instructions, and pinouts typed again from datasheets. Does not import layout3/route3."""
import csv, re, itertools
C='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
def h(s): return (C.index(s[0])+1,int(s[1:]))
# ---------- Raspberry Pi 40-pin header (official pinout) ----------
PI={1:'3V3',2:'5V',3:'GPIO2_SDA',4:'5V',5:'GPIO3_SCL',6:'GND',7:'GPIO4',8:'GPIO14',9:'GND',10:'GPIO15',11:'GPIO17',12:'GPIO18',13:'GPIO27',14:'GND',
    15:'GPIO22',16:'GPIO23',17:'3V3',18:'GPIO24',19:'GPIO10',20:'GND',21:'GPIO9',22:'GPIO25',23:'GPIO11',24:'GPIO8',25:'GND',26:'GPIO7',27:'ID_SD',28:'ID_SC',
    29:'GPIO5',30:'GND',31:'GPIO6',32:'GPIO12',33:'GPIO13',34:'GND',35:'GPIO19',36:'GPIO16',37:'GPIO26',38:'GPIO20',39:'GND',40:'GPIO21'}
# Pi face-down, body over rows 1-7, pin 1 at E8: odd pins row 8, even row 9, columns E..X
HOLE={}
for k in range(1,41): HOLE[f'PI.{k}']=(5+(k-1)//2, 8 if k%2 else 9)
# ---------- modules, positions re-typed from the step instructions ----------
for i,n in enumerate(['VM','VCC','GND_a','AO1','AO2','BO2','BO1','GND_b']): HOLE['TB.'+n]=(2,13+i)
for i,n in enumerate(['PWMA','AIN2','AIN1','STBY','BIN1','BIN2','PWMB','GND_c']): HOLE['TB.'+n]=(8,13+i)
for i,n in enumerate(['A3','A2','A1','A0','ALRT','ADDR','SDA','SCL','GND','VDD']): HOLE['ADS.'+n]=(13+i,14)
HOLE.update({'BUCKP.IN+':h('B23'),'BUCKP.IN-':h('E23'),'BUCKP.OUT+':h('B29'),'BUCKP.OUT-':h('E29'),
             'BUCKS.OUT-':h('H23'),'BUCKS.OUT+':h('K23'),'BUCKS.IN-':h('H29'),'BUCKS.IN+':h('K29'),
             'C1.+':h('S22'),'C1.-':h('U22'),'C2.+':h('S27'),'C2.-':h('U27'),
             'SOIL.VCC':h('W20'),'SOIL.GND':h('X20'),'SOIL.DO':h('Y20'),'SOIL.AO':h('Z20'),
             'BAT.+':h('A22'),'BAT.-':h('A30'),'MOT.L1':h('A16'),'MOT.L2':h('A17'),'MOT.R2':h('A18'),'MOT.R1':h('A19')})
for s,r in (('S1',25),('S2',27),('S3',29)):
    HOLE[s+'.-']=h(f'N{r}'); HOLE[s+'.+']=h(f'O{r}'); HOLE[s+'.S']=h(f'P{r}')
assert len(set(HOLE.values()))==len(HOLE), 'two pins share a hole'
AT={v:k for k,v in HOLE.items()}
# joined on the module itself
INTERNAL=[('TB.GND_a','TB.GND_b'),('TB.GND_b','TB.GND_c'),('BUCKP.IN-','BUCKP.OUT-'),('BUCKS.IN-','BUCKS.OUT-')]
# ---------- what SHOULD be connected (function level) ----------
EXPECT={
 'BAT+':['BAT.+','TB.VM','BUCKP.IN+','BUCKS.IN+','C1.+'],
 'GND':['BAT.-','PI.34','TB.GND_c','BUCKP.OUT-','BUCKS.IN-','ADS.GND','ADS.ADDR','S1.-','S2.-','S3.-','SOIL.GND','C1.-','C2.-'],
 '5V_PI':['BUCKP.OUT+','PI.2','PI.4'],
 '5V_SERVO':['BUCKS.OUT+','S1.+','S2.+','S3.+','C2.+'],
 '3V3':['PI.1','TB.VCC','TB.STBY','TB.PWMA','TB.PWMB','ADS.VDD'],
 'SDA':['PI.3','ADS.SDA'],'SCL':['PI.5','ADS.SCL'],
 'AIN1':['PI.16','TB.AIN1'],'AIN2':['PI.18','TB.AIN2'],'BIN1':['PI.12','TB.BIN1'],'BIN2':['PI.22','TB.BIN2'],
 'PAN':['PI.32','S1.S'],'TILT':['PI.38','S2.S'],'LIFT':['PI.36','S3.S'],'SOILPWR':['PI.40','SOIL.VCC'],'SOILAO':['SOIL.AO','ADS.A0'],
 'ML1':['MOT.L1','TB.AO1'],'ML2':['MOT.L2','TB.AO2'],'MR2':['MOT.R2','TB.BO2'],'MR1':['MOT.R1','TB.BO1']}
# pin-function sanity of the chosen Pi pins
want={'PI.1':'3V3','PI.2':'5V','PI.4':'5V','PI.3':'GPIO2_SDA','PI.5':'GPIO3_SCL','PI.34':'GND','PI.16':'GPIO23','PI.18':'GPIO24','PI.12':'GPIO18',
      'PI.22':'GPIO25','PI.32':'GPIO12','PI.38':'GPIO20','PI.36':'GPIO16','PI.40':'GPIO21'}
for p,f in want.items(): assert PI[int(p[3:])]==f,(p,f)
# ---------- read the delivered wire list ----------
rows=list(csv.DictReader(open('tarlAI_perfboard_v3_wire_list.csv')))
W=[]
for r in rows:
    pts=[h(r['from hole'])]+([h(x.strip()) for x in r['bends at'].split('>')] if r['bends at']!='straight' else [])+[h(r['to hole'])]
    full=[pts[0]]
    for a,b in zip(pts,pts[1:]):
        assert a[0]==b[0] or a[1]==b[1], ('diagonal',r['#'])
        n=max(abs(b[0]-a[0]),abs(b[1]-a[1])); sx=(b[0]>a[0])-(b[0]<a[0]); sy=(b[1]>a[1])-(b[1]<a[1])
        full+=[(a[0]+sx*i,a[1]+sy*i) for i in range(1,n+1)]
    W.append((int(r['#']),r,pts,full))
prob=[]
# 1 every wire ends on pins, touches nothing in between
for i,r,pts,full in W:
    for e in (full[0],full[-1]):
        if e not in AT: prob.append(f'wire {i} ends on empty hole')
    for v in full[1:-1]:
        if v in AT: prob.append(f'wire {i} passes over {AT[v]} at {C[v[0]-1]}{v[1]}')
    if len(set(full))!=len(full): prob.append(f'wire {i} loops')
# 2 no two wires share a segment; crossings only straight-over-straight
seg={}; use={}
for i,r,pts,full in W:
    for a,b in zip(full,full[1:]):
        k=frozenset((a,b))
        if k in seg: prob.append(f'wires {seg[k]} and {i} lie on top of each other')
        seg[k]=i
    for j,v in enumerate(full):
        if 0<j<len(full)-1:
            a,b=full[j-1],full[j+1]; m='H' if a[1]==b[1] else ('V' if a[0]==b[0] else 'bend')
            use.setdefault(v,[]).append((i,m))
for v,l in use.items():
    if len(l)>1:
        if len(l)>2 or l[0][1]==l[1][1] or 'bend' in (l[0][1],l[1][1]): prob.append(f'messy crossing at {v}: {l}')
# 3 connectivity: wires join only their two end pins (insulated)
par={k:k for k in HOLE}
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for i,r,pts,full in W: par[f(AT[full[0]])]=f(AT[full[-1]])
for a,b in INTERNAL: par[f(a)]=f(b)
groups={}
for k in HOLE: groups.setdefault(f(k),set()).add(k)
for net,pins in EXPECT.items():
    g=groups[f(pins[0])]
    missing=[p for p in pins if f(p)!=f(pins[0])]
    extra=[p for p in g if p not in pins and not any(p in pr for pr in INTERNAL)]
    if missing: prob.append(f'{net}: NOT connected: {missing}')
    if extra: prob.append(f'{net}: wrongly connected to {extra}')
roots=[f(p[0]) for p in EXPECT.values()]
if len(set(roots))!=len(roots): prob.append('two different nets are shorted together!')
# 4 nothing else touched
used={AT[v] for i,r,pts,full in W for v in (full[0],full[-1])}
for p in HOLE:
    if p not in used and any(p in v for v in EXPECT.values()) and not any(p in pr for pr in INTERNAL): prob.append(f'{p} expected but untouched')
untouched_ok=[p for p in HOLE if p not in used]
# 5 wire ends per pin
cnt={}
for i,r,pts,full in W:
    for e in (full[0],full[-1]): cnt[e]=cnt.get(e,0)+1
# 6 the text in the instructions
ids=lambda net:[i for i,r,_,_ in W if r['net']==net]
assert ids('5V_PI')==[17,18] and [x for x in W if x[0]==18][0][1]['from hole'] in ('F9','E9'), 'step 13 text'
assert sorted(ids('MOT_L1')+ids('MOT_L2')+ids('MOT_R1')+ids('MOT_R2'))==[23,24,25,26], 'motor wire numbers'
assert ids('3V3')==[27,28,29,30,31] and min(i for i,r,_,_ in W if r['net'] not in('GND','BAT+','5V_PI','5V_SERVO','3V3') and not r['net'].startswith('MOT'))==32
assert ids('GND')==list(range(1,13)) and ids('BAT+')==[13,14,15,16]
print('wires:',len(W),' max wire ends on one pin:',max(cnt.values()),' crossings:',sum(1 for l in use.values() if len(l)>1))
print('pins left unconnected on purpose:',sorted(p for p in untouched_ok if not p.startswith('PI.')),'+ Pi pins',sorted(int(p[3:]) for p in untouched_ok if p.startswith('PI.')))
print('PROBLEMS:' if prob else 'NO PROBLEMS FOUND', *prob, sep='\n')
