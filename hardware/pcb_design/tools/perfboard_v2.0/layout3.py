"""tarlAI perfboard v3 - user's own placement. Board 26 x 30 holes. Columns A..Z (1..26) left->right, rows 1..30 top->bottom, TOP view."""
COLS='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
NC,NR=26,30
def name(c,r): return f'{COLS[c-1]}{r}'
# J1 female 2x20, Pi Zero plugs in FACE-DOWN, body over rows 1-7. Pin 1 = E8, odd pins row 8, even pins row 9
def j1(k): return (5+(k-1)//2, 8 if k%2 else 9)
J1={k:j1(k) for k in range(1,41)}
J1FUNC={1:'3V3',2:'5V',3:'SDA',4:'5V',5:'SCL',6:'GND',9:'GND',12:'GPIO18',14:'GND',16:'GPIO23',17:'3V3',18:'GPIO24',20:'GND',22:'GPIO25',
        25:'GND',30:'GND',32:'GPIO12',34:'GND',36:'GPIO16',38:'GPIO20',39:'GND',40:'GPIO21'}
TB_L=['VM','VCC','GND1','AO1','AO2','BO2','BO1','GND2']          # column B, rows 13-20
TB_R=['PWMA','AIN2','AIN1','STBY','BIN1','BIN2','PWMB','GND3']   # column H, rows 13-20
ADS=['A3','A2','A1','A0','ALRT','ADDR','SDA','SCL','GND','VDD']  # row 14, columns M-V (module is upside-down, as in the photo)
PARTS={
 'J1':  dict(desc='Female 2x20 header - Pi Zero plugs in face-down',pins={str(k):v for k,v in J1.items()},box=(4.4,7.4,24.6,9.6)),
 'U1':  dict(desc='TB6612FNG motor driver',pins={**{n:(2,13+i) for i,n in enumerate(TB_L)},**{n:(8,13+i) for i,n in enumerate(TB_R)}},box=(1.45,12.45,8.55,20.6)),
 'U2':  dict(desc='ADS1115 ADC',pins={n:(13+i,14) for i,n in enumerate(ADS)},box=(12.4,13.45,22.9,19.3)),
 'BUCK_P':dict(desc='MP1584 #1  5 V for the Pi',pins={'IN+':(2,23),'IN-':(5,23),'OUT+':(2,29),'OUT-':(5,29)},box=(1.45,22.4,5.55,29.7)),
 'BUCK_S':dict(desc='MP1584 #2  5 V for the servos (turned 180 deg)',pins={'OUT-':(8,23),'OUT+':(11,23),'IN-':(8,29),'IN+':(11,29)},box=(7.45,22.4,11.55,29.7)),
 'S1':  dict(desc='Servo 1 (pan)  1x3 male',pins={'-':(14,25),'+':(15,25),'S':(16,25)},box=(13.5,24.6,16.5,25.4)),
 'S2':  dict(desc='Servo 2 (tilt) 1x3 male',pins={'-':(14,27),'+':(15,27),'S':(16,27)},box=(13.5,26.6,16.5,27.4)),
 'S3':  dict(desc='Servo 3 (lift) 1x3 male',pins={'-':(14,29),'+':(15,29),'S':(16,29)},box=(13.5,28.6,16.5,29.4)),
 'SOIL':dict(desc='Soil sensor module, pins bent down',pins={'VCC':(23,20),'GND':(24,20),'DO':(25,20),'AO':(26,20)},box=(22.4,21.0,26.7,32.0)),
 'C1':  dict(desc='470 uF 16 V electrolytic (battery)',pins={'+':(19,22),'-':(21,22)},box=(18.45,20.45,21.55,23.55),round=True),
 'C2':  dict(desc='470 uF 16 V electrolytic (servo 5 V)',pins={'+':(19,27),'-':(21,27)},box=(18.45,25.45,21.55,28.55),round=True),
 'BAT': dict(desc='Battery wires (+ comes from the switch)',pins={'+':(1,22),'-':(1,30)},box=None),
 'MOT': dict(desc='Motor wires',pins={'L1':(1,16),'L2':(1,17),'R2':(1,18),'R1':(1,19)},box=None),
}
NETS={
 'BAT+':[('BAT','+'),('BUCK_P','IN+'),('BUCK_S','IN+'),('U1','VM'),('C1','+')],
 'GND':[('BAT','-'),('J1','34'),('BUCK_P','IN-'),('BUCK_P','OUT-'),('BUCK_S','IN-'),('BUCK_S','OUT-'),('U1','GND1'),('U1','GND2'),('U1','GND3'),
        ('U2','GND'),('U2','ADDR'),('S1','-'),('S2','-'),('S3','-'),('SOIL','GND'),('C1','-'),('C2','-')],
 '5V_PI':[('BUCK_P','OUT+'),('J1','2'),('J1','4')],
 '5V_SERVO':[('BUCK_S','OUT+'),('S1','+'),('S2','+'),('S3','+'),('C2','+')],
 '3V3':[('J1','1'),('U2','VDD'),('U1','VCC'),('U1','STBY'),('U1','PWMA'),('U1','PWMB')],
 'AIN1':[('J1','16'),('U1','AIN1')],'AIN2':[('J1','18'),('U1','AIN2')],'BIN1':[('J1','12'),('U1','BIN1')],'BIN2':[('J1','22'),('U1','BIN2')],
 'PAN':[('J1','32'),('S1','S')],'TILT':[('J1','38'),('S2','S')],'LIFT':[('J1','36'),('S3','S')],
 'SDA':[('J1','3'),('U2','SDA')],'SCL':[('J1','5'),('U2','SCL')],'SOIL_PWR':[('J1','40'),('SOIL','VCC')],'SOIL_AO':[('SOIL','AO'),('U2','A0')],
 'MOT_L1':[('U1','AO1'),('MOT','L1')],'MOT_L2':[('U1','AO2'),('MOT','L2')],'MOT_R2':[('U1','BO2'),('MOT','R2')],'MOT_R1':[('U1','BO1'),('MOT','R1')],
}
NC_PINS=[('U2','ALRT'),('U2','A1'),('U2','A2'),('U2','A3'),('SOIL','DO')]
PIN_NET={}
for n,lst in NETS.items():
    for p,pn in lst: PIN_NET[PARTS[p]['pins'][pn]]=n
ALLPINS={}
for p,d in PARTS.items():
    for pn,xy in d['pins'].items():
        assert xy not in ALLPINS, (p,pn,xy,ALLPINS.get(xy)); ALLPINS[xy]=(p,pn)
for k in range(1,41):
    if str(k) not in [pn for p,pn in sum(NETS.values(),[]) if p=='J1']: pass
