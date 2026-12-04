import sys, pickle, numpy as np, trimesh
sys.path.insert(0,'/home/claude/work')
import asm, zr
from m64 import toM, toT
from shapely.geometry import Point
from design import *; import gen
OUT=sys.argv[1]; W='/home/claude/work/out7/'
BASE_TOP=16.72
# PCB frame -> chassis frame: x = Y + 9.5, y = Z + BASE_TOP + STAND_H, z = X - 42.5   (proper rotation)
T=np.eye(4); T[:3,:3]=[[0,1,0],[0,0,1],[1,0,0]]; T[:3,3]=[9.5,BASE_TOP+gen.STAND_H,-42.5]
pcb=trimesh.load(OUT+'/tarlAI_motherboard.stl'); pcb.apply_transform(T)
C,PI,r=pickle.load(open(OUT+'/board.pkl','rb'))
# component envelopes above the board top (mm): module heights incl. female sockets
H={'U1':16,'U2':14,'TB1':11,'TB2':11,'TB3':11,'TB4':11,'SERVO1':12,'SERVO2':12,'SOIL1':12,'J1':18}   # J1: box header 9.1 + IDC plug + cable bend
env=[]
for ref,c in C.items():
    b=c.body; bx=trimesh.creation.box(extents=[b[2]-b[0],b[3]-b[1],H[ref]]); bx.apply_translation([(b[0]+b[2])/2,(b[1]+b[3])/2,BT+H[ref]/2]); env.append(bx)
envm=trimesh.util.concatenate(env); envm.apply_transform(T)
# base with M3 holes for the standoffs
base=asm.base_to_asm(trimesh.load(W+'tarlAI_base.stl'))
B=toM(base)
for x,y in MOUNT:
    cx,cz=y+9.5,x-42.5
    cyl=trimesh.creation.cylinder(radius=gen.M3/2,height=20,sections=40); cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0])); cyl.apply_translation([cx,15,cz])
    B=B-toM(cyl)
newbase=toT(B)
# ---- Pi deck, spacers, Pi 4 envelope (tallest supported Pi), ribbon fold ----
DECK_Y=BASE_TOP+gen.STAND_H+BT+22.0
Td=np.eye(4); Td[:3,:3]=[[0,1,0],[0,0,1],[1,0,0]]; Td[:3,3]=[6,DECK_Y,-46]
deck=trimesh.load(OUT+'/tarlAI_pi_deck.stl'); deck.apply_transform(Td)
sps=[]
for x,y in MOUNT:
    s_=trimesh.load(OUT+'/tarlAI_pi_deck_spacer_x4.stl'); s_.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])); s_.apply_translation([y+9.5,BASE_TOP+gen.STAND_H+BT,x-42.5]); sps.append(s_)
spacers=trimesh.util.concatenate(sps)
py0=DECK_Y+3+5          # Pi PCB bottom on 5 mm bosses
def cbox(x0,x1,y0,y1,z0,z1):
    b=trimesh.creation.box(extents=[x1-x0,y1-y0,z1-z0]); b.apply_translation([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2]); return b
pienv=trimesh.util.concatenate([cbox(11,67,py0,py0+11.5,-32,32),      # board + SoC/heatsink
                                cbox(11,67,py0,py0+17.5,32,53),       # USB / Ethernet end
                                cbox(60.5,66.5,py0,py0+13,-27.5,28.5),  # GPIO header + IDC plug
                                cbox(60.5,77,py0+13,py0+16,-27.5,28.5),# ribbon fold over the edge
                                cbox(76.5,79.5,DECK_Y-20,py0+16,-27.5,28.5)])  # ribbon drop past the deck edge
print('Pi deck top y',round(DECK_Y+3,2),'Pi PCB y',round(py0,2),'Pi envelope top y',round(pienv.bounds[1][1],2))
parts={'base':newbase,'roof':trimesh.load(W+'tarlAI_Roof_pantilt.stl'),'door':trimesh.load(W+'tarlAI_Rear_door.stl'),
       'cockpit':trimesh.load(W+'tarlAI_Front_Cockpit.stl'),'wallL':trimesh.load(W+'tarlAI_Wall_Left.stl'),'wallR':trimesh.load(W+'tarlAI_Wall_Right.stl')}
res={}
for k,m in parts.items():
    res['deck-'+k]=round((toM(deck)^toM(m)).volume(),3); res['spacers-'+k]=round((toM(spacers)^toM(m)).volume(),3); res['pi-'+k]=round((toM(pienv)^toM(m)).volume(),3)
    res['pcb-'+k]=round((toM(pcb)^toM(m)).volume(),3)
    res['parts-'+k]=round((toM(envm)^toM(m)).volume(),3)
res['deck-boardparts']=round((toM(deck)^toM(envm)).volume(),3); res['pi-boardparts']=round((toM(pienv)^toM(envm)).volume(),3)
print('overlaps (mm^3):',{k:v for k,v in res.items() if v>0} or 'none', '| pairs checked',len(res))
print('pcb chassis bounds',pcb.bounds.round(2).tolist(),'envelope top y',round(envm.bounds[1][1],1),'roof underside y 77.5')
# base holes check: standoff circles sit on solid plate
import sec
holes=[]
for p in sec.section_polys(newbase,1,15.2):
    for h in p.interiors:
        hb=np.array(h.bounds); holes.append(((hb[0]+hb[2])/2,(hb[1]+hb[3])/2,hb[2]-hb[0]))
new=[h for h in holes if any(abs(h[0]-(y+9.5))<0.3 and abs(h[1]-(x-42.5))<0.3 for x,y in MOUNT)]
print('new base holes',[tuple(round(v,2) for v in h) for h in new])
# base: the standoff footprint must not overlap existing openings
from shapely.geometry import Polygon
foot=[Point(y+9.5,x-42.5).buffer(gen.STAND_OD/2) for x,y in MOUNT]
op=[Point(h[0],h[1]).buffer(h[2]/2) for h in holes if h not in new]
ps=sec.section_polys(newbase,1,15.2)
solid=ps[0] if len(ps)==1 else max(ps,key=lambda p:p.area)
from shapely.geometry import Polygon as Pg
outer=Pg(solid.exterior)
others=[Pg(h) for h in solid.interiors if not any(Pg(h).contains(Point(y+9.5,x-42.5)) for x,y in MOUNT)]
print('standoff seats fully on plate:',[ (outer.contains(f) and not any(f.intersects(h) for h in others)) for f in foot])
print('nearest existing opening to a standoff (mm):',round(min(f.distance(h) for f in foot for h in others),2))
newbase_out=newbase.copy()
Tb=np.eye(4);Tb[:3,:3]=[[1,0,0],[0,0,1],[0,-1,0]];Tb[:3,3]=[-34,13.72,57.6]; newbase_out.apply_transform(np.linalg.inv(Tb))
newbase_out.export(OUT+'/tarlAI_base_motherboard.stl')
pcb.export(OUT+'/_pcb_in_chassis.stl')
pickle.dump((pcb,envm,parts,deck,spacers,pienv),open(OUT+'/chassis.pkl','wb'))
