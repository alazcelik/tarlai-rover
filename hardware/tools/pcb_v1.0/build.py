import pcbnew, json, os
OX,OY=100.0,50.0
W,H=70.0,100.0
LIB='/home/claude/work/pcb2/tarlai.pretty'; KL='/usr/share/kicad/footprints/'
mm=pcbnew.FromMM
def V(x,y): return pcbnew.VECTOR2I(mm(OX+x),mm(OY+y))
board=pcbnew.BOARD()
# ---- outline (rounded rectangle) ----
r=2.0
def seg(a,b):
    s=pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*b)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
def arc(c,start,ang):
    s=pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(*c)); s.SetStart(V(*start)); s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang,pcbnew.DEGREES_T)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
seg((r,0),(W-r,0)); seg((W,r),(W,H-r)); seg((W-r,H),(r,H)); seg((0,H-r),(0,r))
arc((W-r,r),(W-r,0),90); arc((W-r,H-r),(W,H-r),90); arc((r,H-r),(r,H),90); arc((r,r),(0,r),90)
# ---- nets ----
NETS={}
def net(n):
    if n not in NETS:
        ni=pcbnew.NETINFO_ITEM(board,n); board.Add(ni); NETS[n]=ni
    return NETS[n]
def place(lib,name,ref,x,y,rot=0,nets=None,val=None):
    f=pcbnew.FootprintLoad(lib,name); f.SetReference(ref); f.SetValue(val or name)
    f.SetPosition(V(x,y)); f.SetOrientationDegrees(rot); board.Add(f)
    for p in f.Pads():
        n=(nets or {}).get(p.GetNumber())
        if n: p.SetNet(net(n))
    return f
# J1 Pi (pin1 at 10.87, 25.73)
PI={1:'3V3',17:'3V3',2:'5V_PI',4:'5V_PI',3:'SDA',5:'SCL',12:'BIN1',16:'AIN1',18:'AIN2',22:'BIN2',32:'PAN',36:'LIFT',38:'TILT',40:'SOIL_PWR'}
for g in (6,9,14,20,25,30,34,39): PI[g]='GND'
place(LIB,'PiZero_FaceDown_2x20_Female','J1',10.87,25.73,nets={str(k):v for k,v in PI.items()},val='Pi Zero 2 W socket')
TBY=40.0
place(LIB,'TB6612_Breakout_2x1x8_Female','U1',5.0,TBY,nets={'1':'BAT+','2':'3V3','3':'GND','4':'MOT_L1','5':'MOT_L2','6':'MOT_R2','7':'MOT_R1','8':'GND',
      '9':'3V3','10':'AIN2','11':'AIN1','12':'3V3','13':'BIN1','14':'BIN2','15':'3V3','16':'GND'},val='TB6612FNG')
place(LIB,'ADS1115_Breakout_1x10_Female','U2',29.5,TBY,nets={'4':'SOIL_AO','6':'GND','7':'SDA','8':'SCL','9':'GND','10':'3V3'},val='ADS1115')
place(LIB,'Soil_Module_1x4_Female','J2',58.5,42.0,nets={'1':'SOIL_PWR','2':'GND','4':'SOIL_AO'},val='Soil sensor')
BY=63.0
place(LIB,'MP1584_Module_Female','U3',46.0,BY,nets={'1':'BAT+','2':'GND','3':'5V_PI','4':'GND'},val='MP1584 5V Pi')
place(LIB,'MP1584_Module_Female','U4',58.5,BY,nets={'1':'BAT+','2':'GND','3':'5V_SERVO','4':'GND'},val='MP1584 5V servo')
place(KL+'Capacitor_THT.pretty','CP_Radial_D8.0mm_P3.50mm','C1',37.5,62.0,nets={'1':'BAT+','2':'GND'},val='470uF 16V')
place(KL+'Capacitor_THT.pretty','CP_Radial_D8.0mm_P3.50mm','C2',36.5,71.5,nets={'1':'5V_SERVO','2':'GND'},val='470uF 16V')
for i,(ref,sig) in enumerate((('J3','PAN'),('J4','TILT'),('J5','LIFT'))):
    place(LIB,'Servo_1x3_Male',ref,24.0,64.0+i*5.08,nets={'1':'GND','2':'5V_SERVO','3':sig},val='Servo')
XT='Connector_AMASS.pretty'
place(KL+XT,'AMASS_XT60PW-F_1x02_P7.20mm_Horizontal','J7',11.25,84.0,180,nets={'1':'MOT_L2','2':'MOT_L1'},val='XT60 female - left motor')
place(KL+XT,'AMASS_XT60PW-F_1x02_P7.20mm_Horizontal','J8',28.75,84.0,180,nets={'1':'MOT_R1','2':'MOT_R2'},val='XT60 female - right motor')
place(KL+XT,'AMASS_XT60PW-M_1x02_P7.20mm_Horizontal','J6',53.45,84.0,180,nets={'1':'GND','2':'BAT+'},val='XT60 male - battery')
for i,(x,y) in enumerate(((3.5,34.0),(66.5,34.0),(3.5,96.5),(66.5,96.5))):
    place(LIB,'MountingHole_M3_Head5.5',f'H{i+1}',x,y,val='M3')
# hide reference designators of holes
for f in board.GetFootprints():
    if f.GetReference().startswith('H'): f.Reference().SetVisible(False)
    else: f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
# ---- board texts ----
def T(s,x,y,size=1.0,rot=0,layer=pcbnew.F_SilkS,bold=False):
    t=pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(V(x,y)); t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(mm(size),mm(size)))
    t.SetTextThickness(mm(0.2 if size>=1.2 else 0.15)); t.SetTextAngleDegrees(rot); t.SetBold(bold); t.SetMirrored(layer==pcbnew.B_SilkS); board.Add(t)
T('MOTOR LEFT',14.85,80.45,0.8,bold=True); T('MOTOR RIGHT',32.35,80.45,0.8,bold=True); T('BATTERY 2S',49.85,80.45,0.8,bold=True)
T('5V PI',49.81,60.9,0.9,bold=True); T('5V SERVOS',62.31,60.9,0.9,bold=True)
T('PAN',20.6,64.0,0.9,bold=True); T('TILT',20.6,69.08,0.9,bold=True); T('LIFT',20.6,74.16,0.9,bold=True)
T('C1',42.9,57.6,0.8); T('C2',42.2,67.2,0.8)
T('tarlAI',11.0,66.0,2.0,bold=True); T('rover board v1',11.0,69.5,1.0)
T('tarlAI rover board v1 - all through-hole',35,93.0,1.2,layer=pcbnew.B_SilkS)
# ---- hand-routed power / motor tracks (locked so the autorouter keeps them) ----
def trk(netname,layer,pts,w):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(board); t.SetStart(V(x1,y1)); t.SetEnd(V(x2,y2)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net(netname)); t.SetLocked(True); board.Add(t)
F,B=pcbnew.F_Cu,pcbnew.B_Cu
trk('MOT_L1',F,[(5,47.62),(9.5,47.62),(17.5,55.62),(17.5,80.5),(18.45,81.45),(18.45,84)],1.2)
trk('MOT_L2',F,[(5,50.16),(8.0,50.16),(14.0,56.16),(14.0,80.5),(11.25,83.25),(11.25,84)],1.2)
trk('MOT_R2',B,[(5,52.7),(11.5,52.7),(18.5,59.7),(21.8,59.7),(21.8,76.5),(31.0,76.5),(35.95,81.45),(35.95,84)],1.2)
trk('MOT_R1',B,[(5,55.24),(9.0,55.24),(15.5,61.74),(15.5,78.5),(17.0,80.0),(26.75,80.0),(28.75,82.0),(28.75,84)],1.2)
trk('BAT+',B,[(46.25,84),(43.5,81.25),(43.5,59.0)],1.5)
trk('BAT+',B,[(43.5,59.0),(37.5,59.0),(37.5,62)],1.5)
trk('BAT+',B,[(43.5,59.0),(46,59.0),(46,63)],1.5)
trk('BAT+',B,[(46,59.0),(58.5,59.0),(58.5,63)],1.5)
trk('BAT+',B,[(37.5,59.0),(25,59.0),(25,37.5),(5,37.5),(5,40)],1.5)
trk('5V_PI',F,[(46,78.24),(50,74.24),(50,66.5),(56,66.5),(56,32),(13.41,32),(13.41,28.27)],1.0)
trk('5V_PI',F,[(10.87,28.27),(13.41,28.27)],1.0)
trk('5V_SERVO',F,[(58.5,78.24),(56.5,80.24),(38.5,80.24),(36.5,78.24),(36.5,71.5)],1.0)
trk('5V_SERVO',F,[(36.5,71.5),(26.54,71.5)],1.0)
trk('5V_SERVO',F,[(26.54,64),(26.54,69.08),(26.54,71.5)],1.0)
trk('5V_SERVO',F,[(26.54,71.5),(26.54,74.16)],1.0)
trk('GND',B,[(53.45,84),(53.62,78.24)],1.5)
board.SetFileName('/home/claude/work/pcb2/tarlai.kicad_pcb')
pcbnew.SaveBoard('/home/claude/work/pcb2/tarlai.kicad_pcb',board)
print('footprints',len(board.GetFootprints()),'nets',len(NETS))
