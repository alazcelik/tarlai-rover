import trimesh,numpy as np,asm,sys,json,os
from meshops import stretch, move
from band import insert_band
DW=float(sys.argv[1]); DH=float(sys.argv[2]); OUT=sys.argv[3]
X2=71.0     # single cut plane right of every hole/window/text; left wall & left half stay in original position
def widen(m): return stretch(m,0,X2,DW,+1)
YC={'roof':58.8,'cockpit':60.6,'door':55.3}   # height inserted above the wall tops (y=60)
roof=insert_band(widen(trimesh.load('Roof.stl')),1,YC['roof'],DH)
ck  =insert_band(widen(trimesh.load('cockpit_t.stl')),1,YC['cockpit'],DH)
door=insert_band(widen(trimesh.load('door_t.stl')),1,YC['door'],DH)
base=widen(asm.base_to_asm(trimesh.load('base_2.stl')))
wl=trimesh.load('wallL_t.stl'); wr=move(trimesh.load('wallR_t.stl'),[DW,0,0])
os.makedirs(OUT,exist_ok=True)
Tb=np.eye(4);Tb[:3,:3]=[[1,0,0],[0,0,1],[0,-1,0]];Tb[:3,3]=[-34,13.72,57.6]
b=base.copy(); b.apply_transform(np.linalg.inv(Tb))
files={'tarlAI_Roof.stl':roof,'tarlAI_Rear_door.stl':door,'tarlAI_Front_Cockpit.stl':ck,'tarlAI_base.stl':b,
       'tarlAI_Wall_Left.stl':wl,'tarlAI_Wall_Right.stl':wr}
for f,m in files.items(): m.export(f'{OUT}/{f}')
trimesh.util.concatenate([roof,door,ck,base,wl,wr]).export(f'{OUT}/tarlAI_assembly_preview_DO_NOT_PRINT.stl')
print(json.dumps({f:{'wt':bool(m.is_watertight),'ext':m.extents.round(2).tolist()} for f,m in files.items()}))
