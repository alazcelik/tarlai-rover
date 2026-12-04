"""tarlAI perfboard v2 - 24 x 26 holes (7x9 cm board cut to 7x7). Columns A..X (1..24), rows 1..26, TOP view."""
COLS='ABCDEFGHIJKLMNOPQRSTUVWX'
def name(c,r): return f'{COLS[c-1]}{r}'
NC,NR=24,26
# ---------- J1: female 2x20, Pi Zero plugs in FACE-DOWN. Pin 1 at V3 ----------
def j1(k): return (22-(k-1)//2, 3 if k%2 else 2)
J1={k:j1(k) for k in range(1,41)}
J1FUNC={1:'3V3',2:'5V',3:'SDA',4:'5V',5:'SCL',6:'GND',9:'GND',11:'GPIO17',12:'GPIO18',13:'GPIO27',14:'GND',15:'GPIO22',16:'GPIO23',
        17:'3V3',18:'GPIO24',20:'GND',25:'GND',30:'GND',32:'GPIO12',33:'GPIO13',34:'GND',39:'GND'}
# ---------- parts: pins (col,row) ----------
PARTS={
 'J1':  dict(desc='Female 2x20 header (Pi Zero face-down)',pins={str(k):v for k,v in J1.items()},box=(2.5,1.5,22.5,3.5)),
 'BUCK_S':dict(desc='MP1584 #1  5 V  SERVOS (lies flat under the Pi)',pins={'IN+':(2,7),'IN-':(2,10),'OUT+':(10,7),'OUT-':(10,10)},box=(2.6,5.6,9.4,11.4)),
 'BUCK_P':dict(desc='MP1584 #2  5 V  PI (lies flat under the Pi)',pins={'IN+':(14,7),'IN-':(14,10),'OUT+':(22,7),'OUT-':(22,10)},box=(14.6,5.6,21.4,11.4)),
 'U1':  dict(desc='TB6612FNG on 2 x 8 female headers',pins=dict(zip(['PWMA','AIN2','AIN1','STBY','BIN1','BIN2','PWMB','GND1'],[(c,16) for c in range(3,11)]))|
                                                         dict(zip(['VM','VCC','GND2','AO1','AO2','BO2','BO1','GND3'],[(c,22) for c in range(3,11)])),box=(2.2,15.2,10.8,22.8)),
 'U2':  dict(desc='ADS1115 on 1 x 10 female header',pins=dict(zip(['VDD','GND','SCL','SDA','ADDR','ALRT','A0','A1','A2','A3'],[(c,15) for c in range(14,24)])),box=(12.9,14.0,24.1,21.3)),
 'S1':  dict(desc='Servo 1 PAN (GPIO12)',pins={'S':(12,23),'+':(12,24),'-':(12,25)},box=(11.5,22.5,12.5,25.5)),
 'S2':  dict(desc='Servo 2 TILT (GPIO13)',pins={'S':(14,23),'+':(14,24),'-':(14,25)},box=(13.5,22.5,14.5,25.5)),
 'S3':  dict(desc='Servo 3 (GPIO18)',pins={'S':(16,23),'+':(16,24),'-':(16,25)},box=(15.5,22.5,16.5,25.5)),
 'SOIL':dict(desc='Soil sensor module 1 x 4 male header',pins={'VCC':(20,24),'GND':(21,24),'DO':(22,24),'AO':(23,24)},box=(19.5,23.5,23.5,24.5)),
 'C1':  dict(desc='1000 uF 16 V electrolytic (motor supply)',pins={'+':(3,24),'-':(3,25)},box=(2.5,23.5,3.5,25.5)),
 'C2':  dict(desc='470 uF 10 V electrolytic (servo supply)',pins={'+':(17,24),'-':(17,25)},box=(16.6,23.5,17.4,25.5)),
 'BAT': dict(desc='Battery wires (+ through the switch)',pins={'+':(1,26),'-':(2,26)},box=(0.5,25.5,2.5,26.5)),
 'MOT': dict(desc='Motor wires',pins={'L1':(6,25),'L2':(7,25),'R2':(8,25),'R1':(9,25)},box=(5.5,24.5,9.5,25.5)),
}
# ---------- wires: (id, net, kind, waypoints, from, to) ----------
# kind: 'bus' = bare tinned wire, 'pwr' thick insulated, 'sig' insulated, 'link' short leg / solder bridge
W=[]
def w(net,kind,pts,frm,to): W.append(dict(id=len(W)+1,net=net,kind=kind,pts=pts,frm=frm,to=to))
# power
w('BAT+','pwr',[(1,26),(1,7),(2,7)],'BAT +','MP1584 #1 IN+')
w('BAT+','pwr',[(1,23),(3,23),(3,22)],'BAT+ trunk (A23)','TB6612 VM')
w('BAT+','link',[(3,23),(3,24)],'C23','C1 +')
w('BAT+','pwr',[(1,13),(12,13),(12,7),(14,7)],'BAT+ trunk (A13)','MP1584 #2 IN+')
w('5V_PI','pwr',[(22,7),(23,7),(23,2),(22,2)],'MP1584 #2 OUT+','J1 pin 2 (5V)')
w('5V_PI','link',[(22,2),(21,2)],'J1 pin 2','J1 pin 4 (5V)')
w('5V_SERVO','pwr',[(10,7),(11,7),(11,24),(17,24)],'MP1584 #1 OUT+','Servo + rail (L24,N24,P24) + C2 +')
# ground
w('GND','bus',[(2,26),(24,26)],'BAT -','GND bus (row 26)')
w('GND','bus',[(6,1),(20,1)],'J1 GND pins 34,30,20,14,6','top GND bus (row 1)')
for k in (34,30,20,14,6):
    c,r=J1[k]; w('GND','link',[(c,1),(c,r)],f'row-1 bus',f'J1 pin {k} (GND)')
w('GND','sig',[(20,1),(24,1),(24,26)],'top GND bus','GND bus (X26)')
w('GND','link',[(3,25),(3,26)],'C1 -','GND bus')
w('GND','sig',[(5,22),(5,26)],'TB6612 GND','GND bus')
w('GND','sig',[(10,22),(10,26)],'TB6612 GND','GND bus')
for c in (12,14,16,17): w('GND','link',[(c,25),(c,26)],{12:'Servo 1 -',14:'Servo 2 -',16:'Servo 3 -',17:'C2 -'}[c],'GND bus')
w('GND','sig',[(21,24),(21,26)],'Soil GND','GND bus')
w('GND','sig',[(15,15),(15,14),(18,14),(18,15)],'ADS1115 GND','ADS1115 ADDR (address 0x48)')
w('GND','sig',[(18,15),(18,26)],'ADS1115 ADDR','GND bus')
w('GND','sig',[(10,10),(10,16)],'MP1584 #1 OUT-','TB6612 GND (J16)')
w('GND','sig',[(14,10),(14,13),(15,13),(15,14)],'MP1584 #2 OUT-','ADS1115 GND')
# 3.3 V
w('3V3','sig',[(22,3),(22,5),(13,5),(13,15),(14,15)],'J1 pin 1 (3V3)','ADS1115 VDD')
w('3V3','sig',[(14,3),(14,4),(6,4),(6,16)],'J1 pin 17 (3V3)','TB6612 STBY')
w('3V3','sig',[(6,16),(5.5,15.25),(3.5,15.25),(3,16)],'TB6612 STBY','TB6612 PWMA')
w('3V3','sig',[(6,16),(6.5,15.25),(8.5,15.25),(9,16)],'TB6612 STBY','TB6612 PWMB')
w('3V3','sig',[(6,16),(6,17),(4,17),(4,22)],'TB6612 STBY','TB6612 VCC')
# signals
w('AIN1','sig',[(15,2),(15.5,4.5),(5.5,14.0),(5,16)],'J1 pin 16 (GPIO23)','TB6612 AIN1')
w('AIN2','sig',[(14,2),(14.5,4.6),(4.5,14.2),(4,16)],'J1 pin 18 (GPIO24)','TB6612 AIN2')
w('BIN1','sig',[(16,3),(16.4,4.8),(7.5,14.0),(7,16)],'J1 pin 13 (GPIO27)','TB6612 BIN1')
w('BIN2','sig',[(15,3),(15.4,4.9),(8.5,14.2),(8,16)],'J1 pin 15 (GPIO22)','TB6612 BIN2')
w('PAN','sig',[(7,2),(7.5,4.3),(11.6,12.0),(11.6,22.2),(12,23)],'J1 pin 32 (GPIO12)','Servo 1 S')
w('TILT','sig',[(6,3),(6.5,4.6),(12.5,12.2),(13.5,22.2),(14,23)],'J1 pin 33 (GPIO13)','Servo 2 S')
w('SERVO3','sig',[(17,2),(17.5,4.4),(15.6,22.2),(16,23)],'J1 pin 12 (GPIO18)','Servo 3 S')
w('SDA','sig',[(21,3),(21.4,4.6),(17.4,13.6),(17,15)],'J1 pin 3 (GPIO2 SDA)','ADS1115 SDA')
w('SCL','sig',[(20,3),(20.4,4.8),(16.4,13.8),(16,15)],'J1 pin 5 (GPIO3 SCL)','ADS1115 SCL')
w('SOIL_PWR','sig',[(17,3),(18.5,4.2),(19.4,13.4),(19.6,22.6),(20,24)],'J1 pin 11 (GPIO17)','Soil VCC (powered only while reading)')
w('SOIL_A0','sig',[(23,24),(23.5,21.5),(20.5,16.6),(20,15)],'Soil AO','ADS1115 A0')
for a,b,lab in [((6,22),(6,25),'L1'),((7,22),(7,25),'L2'),((8,22),(8,25),'R2'),((9,22),(9,25),'R1')]:
    w('MOTOR_'+lab,'sig',[a,b],'TB6612 '+{'L1':'AO1','L2':'AO2','R2':'BO2','R1':'BO1'}[lab],'Motor pad '+lab)
