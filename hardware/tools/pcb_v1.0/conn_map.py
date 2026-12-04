import json, numpy as np, re
from PIL import Image, ImageDraw, ImageFont
exec(open('gerber_check.py').read().split('# which pad sits where')[0])
PADS=json.load(open('pad_positions.json'))
src=open('verify_pcb.py').read(); ns={}; exec(src[src.index('PIGND='):src.index('# motor terminals')],ns)
NAMES=['Battery + (BAT+)','Ground (GND)','5 V for the Pi','5 V for the servos','3.3 V','SDA','SCL','AIN1 (left motor)','AIN2 (left motor)','BIN1 (right motor)','BIN2 (right motor)',
       'Servo PAN signal','Servo TILT signal','Servo LIFT signal','Soil power','Soil analog -> A0']
EXPECT=[(n,frozenset(e)) for n,e in zip(NAMES,ns['EXPECT'])]+[('Left motor wire 1',frozenset({'TB6612 AO1','Motor-left XT60 pad2'})),('Left motor wire 2',frozenset({'TB6612 AO2','Motor-left XT60 pad1'})),
        ('Right motor wire 1',frozenset({'TB6612 BO1','Motor-right XT60 pad1'})),('Right motor wire 2',frozenset({'TB6612 BO2','Motor-right XT60 pad2'}))]
root2pads={}
for name,(x,y) in PADS.items():
    c=comp('F_Cu',x,y) or comp('B_Cu',x,y); root2pads.setdefault(f(c),set()).add(name)
got={frozenset(v):r for r,v in root2pads.items()}
COLS=['#e41a1c','#4d4d4d','#ff7f00','#f781bf','#c9b000','#17becf','#0b6e78','#377eb8','#6baed6','#984ea3','#c2a5cf','#4daf4a','#a6d96a','#1b7837','#a65628','#d8a46f','#1a237e','#5c6bc0','#00695c','#4db6ac']
ok=[]; root_col={}
for (n,e),c in zip(EXPECT,COLS):
    r=got.get(e); ok.append((n,r is not None,len(e),c))
    if r is not None: root_col[r]=c
print('all present:',all(o[1] for o in ok))
def hexrgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))
imgs=[]
for layer in ('F_Cu','B_Cu'):
    a,lab=lay[layer]; out=np.zeros(a.shape+(3,),np.uint8); out[:]=(255,255,255)
    out[a]=(215,215,215)    # copper that carries no connection (isolated islands)
    for l in range(1,lab.max()+1):
        r=f((layer,l))
        if r in root_col: out[lab==l]=hexrgb(root_col[r])
    im=Image.fromarray(out)
    if layer=='B_Cu': im=im.transpose(Image.FLIP_LEFT_RIGHT)
    imgs.append(im.resize((im.width//2,im.height//2),Image.LANCZOS))
W=imgs[0].width*2+720; H=imgs[0].height+150
canvas=Image.new('RGB',(W,H),'white'); canvas.paste(imgs[0],(30,120)); canvas.paste(imgs[1],(imgs[0].width+60,120))
d=ImageDraw.Draw(canvas)
fb=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30); fr=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
d.text((30,15),'Connection map - read from the Gerber files PCBWay will make. Same colour = connected by copper.',fill='black',font=fb)
d.text((30,75),'TOP copper',fill='#333',font=fr); d.text((imgs[0].width+60,75),'BOTTOM copper (seen from below)',fill='#333',font=fr)
x0=imgs[0].width*2+90; y=130
for n,present,k,c in ok:
    d.rectangle((x0,y,x0+28,y+22),fill=c); d.text((x0+40,y-2),f"{n}  ({k} pads) {'OK' if present else 'MISSING'}",fill='black',font=fr); y+=34
d.text((x0,y+15),'The big dark grey area is the ground (GND)\ncopper fill on both sides. Ground pads join it\nthrough the little spokes around each pad,\nso they need no separate trace.\n\nLight grey pads = pins that are meant\nto stay unused (spare Pi pins, ADS A1-A3,\nALRT, soil DO).',fill='black',font=fr)
canvas.save('out/tarlAI_v1_connection_map.png'); print(canvas.size)
