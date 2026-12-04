"""Generate custom KiCad 7 footprints (all through-hole) for the tarlAI board."""
import os, uuid
P=2.54
LIB='tarlai.pretty'
def u(): return str(uuid.uuid4())
def txt(s,x,y,layer='F.SilkS',size=0.8,rot=0,just=None,bold=False):
    j=f' (justify {just})' if just else ''
    return f'  (fp_text user "{s}" (at {x:.3f} {y:.3f} {rot}) (layer "{layer}") (effects (font (size {size} {size}) (thickness 0.15){" bold" if bold else ""}){j}) (tstamp {u()}))\n'
def line(x1,y1,x2,y2,layer='F.SilkS',w=0.15):
    return f'  (fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) (layer "{layer}") (tstamp {u()}))\n'
def rect(x1,y1,x2,y2,layer='F.SilkS',w=0.15):
    return line(x1,y1,x2,y1,layer,w)+line(x2,y1,x2,y2,layer,w)+line(x2,y2,x1,y2,layer,w)+line(x1,y2,x1,y1,layer,w)
def dashrect(x1,y1,x2,y2,layer='F.SilkS',w=0.15,seg=1.5,gap=1.0):
    s=''
    for (a,b),(c,d) in (((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))):
        L=((c-a)**2+(d-b)**2)**0.5; n=int(L//(seg+gap))
        for i in range(n+1):
            t0=i*(seg+gap)/L; t1=min(1,(i*(seg+gap)+seg)/L)
            if t0>=1: break
            s+=line(a+(c-a)*t0,b+(d-b)*t0,a+(c-a)*t1,b+(d-b)*t1,layer,w)
    return s
def pad(num,x,y,shape='circle',size=1.7,drill=1.0):
    return f'  (pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {size} {size}) (drill {drill}) (layers "*.Cu" "*.Mask") (tstamp {u()}))\n'
def fp(name,descr,body,ref_at=(0,-3),val_at=(0,-4.5),crt=None):
    s=f'(footprint "{name}" (version 20221018) (generator pcbnew)\n  (layer "F.Cu")\n  (descr "{descr}")\n  (attr through_hole)\n'
    s+=f'  (fp_text reference "REF**" (at {ref_at[0]} {ref_at[1]}) (layer "F.SilkS") hide (effects (font (size 1 1) (thickness 0.15))) (tstamp {u()}))\n'
    s+=f'  (fp_text value "{name}" (at {val_at[0]} {val_at[1]}) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))) (tstamp {u()}))\n'
    s+=body
    if crt: s+=rect(*crt,layer='F.CrtYd',w=0.05)
    s+=')\n'
    open(os.path.join(LIB,name+'.kicad_mod'),'w').write(s)
# ---------- J1: Pi Zero face-down 2x20 female ----------
b=''
for k in range(1,41):
    b+=pad(k,((k-1)//2)*P,0 if k%2 else P,'rect' if k==1 else 'circle')
b+=rect(-1.27,-1.27,19*P+1.27,P+1.27)
# Pi outline (face down): pin1 is 8.37 mm from the SD-card edge, header edge 2.23 mm beyond the even row
x0,x1,yb=-8.37,-8.37+65,P+2.23
b+=dashrect(x0,yb-30,x1,yb)
b+=txt('RASPBERRY PI ZERO - PLUGS IN FACE DOWN',(x0+x1)/2,yb-20,size=1.2,bold=True)
b+=txt('chips toward this board',(x0+x1)/2,yb-17.8,size=1.0)
b+=txt('SD CARD',x0+2.2,yb-9,size=1.0,rot=90,bold=True)
b+=txt('<<',x0+2.2,yb-14.5,size=1.0,rot=90)
b+=txt('1',-2.2,0,size=1.0,bold=True)
b+=txt('PIN 1',-1.6,-2.4,size=0.9,bold=True)
b+=txt('40',19*P+2.4,P,size=0.9)
for hx,hy in ((-4.87,-21.73),(53.13,-21.73),(-4.87,1.27),(53.13,1.27)):
    b+=f'  (pad "" np_thru_hole circle (at {hx} {hy}) (size 2.7 2.7) (drill 2.7) (layers "*.Cu" "*.Mask") (tstamp {u()}))\n'
fp('PiZero_FaceDown_2x20_Female','Female 2x20 socket, Raspberry Pi Zero plugged in face-down, pin 1 at the SD-card end',b,crt=(x0-0.5,yb-30.5,x1+0.5,yb+0.5))
# ---------- TB6612FNG breakout on two 1x8 female strips, rows 6 holes apart ----------
L=['VM','VCC','GND','AO1','AO2','BO2','BO1','GND']; R=['PWMA','AIN2','AIN1','STBY','BIN1','BIN2','PWMB','GND']
b=''
for i,n in enumerate(L): b+=pad(i+1,0,i*P,'rect' if i==0 else 'circle'); b+=txt(n,1.5,i*P,size=0.8,just='left')
for i,n in enumerate(R): b+=pad(i+9,6*P,i*P); b+=txt(n,6*P-1.5,i*P,size=0.8,just='right')
b+=rect(-1.3,-1.3,1.3,7*P+1.3)+rect(6*P-1.3,-1.3,6*P+1.3,7*P+1.3)
b+=rect(-2.54,-2.6,6*P+2.54,7*P+2.6,layer='F.Fab',w=0.1)
b+=txt('TB6612FNG',3*P,-2.0,size=1.0,bold=True)
fp('TB6612_Breakout_2x1x8_Female','TB6612FNG breakout on two 1x8 female strips 15.24 mm apart',b,crt=(-2.8,-2.9,6*P+2.8,7*P+2.9))
# ---------- ADS1115 breakout, 1x10 female, body hangs below the pins ----------
A=['A3','A2','A1','A0','ALRT','ADDR','SDA','SCL','GND','VDD']
b=''
for i,n in enumerate(A): b+=pad(i+1,i*P,0,'rect' if i==0 else 'circle'); b+=txt(n,i*P,1.6,size=0.8,rot=90,just='right')
b+=rect(-1.3,-1.3,9*P+1.3,1.3)
b+=rect(-2.6,-1.3,9*P+2.6,16.5,layer='F.Fab',w=0.1)
b+=txt('ADS1115',4.5*P,8.6,size=1.0,bold=True)+txt('(module body hangs here)',4.5*P,10.3,size=0.8)
fp('ADS1115_Breakout_1x10_Female','ADS1115 breakout on a 1x10 female strip',b,crt=(-2.9,-1.6,9*P+2.9,16.8))
# ---------- MP1584 mini module on 4 single female sockets ----------
def mp(name,label):
    b=pad('1',0,0,'rect')+pad('2',3*P,0)+pad('3',0,6*P)+pad('4',3*P,6*P)
    b+=txt('IN+',0,1.9,size=0.8)+txt('IN-',3*P,1.9,size=0.8)+txt('OUT+',0,6*P-1.9,size=0.8)+txt('OUT-',3*P,6*P-1.9,size=0.8)
    b+=rect(-1.75,-1.3,3*P+1.75,6*P+1.3)
    b+=txt(label,1.5*P,3*P-0.7,size=0.9,bold=True)+txt('MP1584',1.5*P,3*P+1.0,size=0.8)
    fp(name,'MP1584 mini buck module on 4 single female sockets (IN+ IN- / OUT+ OUT-)',b,crt=(-2.0,-1.55,3*P+2.0,6*P+1.55))
mp('MP1584_Module_Female','5V')
# ---------- soil sensor 1x4 female, horizontal row (VCC GND DO AO left to right) ----------
S=['VCC','GND','DO','AO']
b=''
for i,n in enumerate(S): b+=pad(i+1,i*P,0,'rect' if i==0 else 'circle'); b+=txt(n,i*P,1.6,size=0.8,rot=90,just='right')
b+=rect(-1.3,-1.3,3*P+1.3,1.3)+txt('SOIL SENSOR',1.5*P,-2.2,size=0.9,bold=True)
fp('Soil_Module_1x4_Female','Soil sensor module (VCC GND DO AO) 1x4 female, horizontal',b,crt=(-1.6,-3.0,3*P+1.6,5.0))
# ---------- servo 1x3 male ----------
b=pad('1',0,0,'rect')+pad('2',P,0)+pad('3',2*P,0)
b+=rect(-1.3,-1.3,2*P+1.3,1.3)
b+=txt('-',0,-2.0,size=0.9,bold=True)+txt('+',P,-2.0,size=0.9,bold=True)+txt('S',2*P,-2.0,size=0.9,bold=True)
fp('Servo_1x3_Male','Servo plug 1x3 male header: - + S',b,crt=(-1.6,-2.8,2*P+1.6,1.6))
b=f'  (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (tstamp {u()}))\n'
b+=f'  (fp_circle (center 0 0) (end 2.75 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (tstamp {u()}))\n'
b+=f'  (fp_circle (center 0 0) (end 2.9 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (tstamp {u()}))\n'
fp('MountingHole_M3_Head5.5','M3 mounting hole, courtyard = 5.5 mm screw head',b)
print(sorted(os.listdir(LIB)))
