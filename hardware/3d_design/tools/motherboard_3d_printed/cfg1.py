# (desc, pin names in order, i, j, di, dj, hole)
CFG={
 'J1':(26,16,15),
 'parts':{
  'TB1':('5V1 logic power in (LM2596 #1)',['+','-'],19,2,2,0,1.3),
  'TB2':('5V8 actuator power in (LM2596 #2)',['-','+'],2,7,0,2,1.3),
  'TB3':('Left track TT motor',['1','2'],6,2,2,0,1.3),
  'TB4':('Right track TT motor',['1','2'],2,18,0,2,1.3),
  'U2':('ADS1115 ADC',['VDD','GND','SCL','SDA','ADDR','ALRT','A0','A1','A2','A3'],32,8,-1,0,1.0),
  'SOIL1':('Capacitive soil sensor',['VCC','GND','AOUT'],32,11,0,1,1.0),
  'SERVO1':('Pan servo MG90S',['SIG','V+','GND'],13,12,1,0,1.0),
  'SERVO2':('Tilt servo MG90S',['SIG','V+','GND'],2,15,0,-1,1.0),
 },
 'dual':{
  'U1':('DRV8833 breakout',((11,11,-1,0,['VM','GND','AIN1','AIN2','BIN1','BIN2']),(11,6,-1,0,['AOUT1','AOUT2','BOUT1','BOUT2','EEP','NC'])),1.0),
 }}
