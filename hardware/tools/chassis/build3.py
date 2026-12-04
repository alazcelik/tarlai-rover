import trimesh,numpy as np,asm,sys,json,os
from meshops import stretch, move
from band import insert_band
DW=float(sys.argv[1]); DH=float(sys.argv[2]); OUT=sys.argv[3]
X1,X2=13.0,71.0; h=DW/2
def widen(m): return stretch(stretch(m,0,X2,h,+1),0,X1,h,-1)
# height is inserted ABOVE the wall line (walls top out at y=60) so everything that meets the walls stays put
YC={'roof':58.8,'cockpit':60.6,'door':55.3}
roof=insert_band(widen(trimesh.load('Roof.stl')),1,YC['roof'],DH)
ck  =insert_band(widen(trimesh.load('cockpit_t.stl')),1,YC['cockpit'],DH)
door=insert_band(widen(trimesh.load('door_t.stl')),1,YC['door'],DH)
base=widen(asm.base_to_asm(trimesh.load('base_2.stl')))
wl=move(trimesh.load('wallL_t.stl'),[-h,0,0]); wr=move(trimesh.load('wallR_t.stl'),[h,0,0])
os.makedirs(OUT,exist_ok=True)
Tb=np.eye(4);Tb[:3,:3]=[[1,0,0],[0,0,1],[0,-1,0]];Tb[:3,3]=[-34,13.72,57.6]
b=base.copy(); b.apply_transform(np.linalg.inv(Tb))
files={'tarlAI_Roof.stl':roof,'tarlAI_Rear_door.stl':door,'tarlAI_Front_Cockpit.stl':ck,'tarlAI_base.stl':b,
       'tarlAI_Wall_Left.stl':wl,'tarlAI_Wall_Right.stl':wr}
for f,m in files.items(): m.export(f'{OUT}/{f}')
trimesh.util.concatenate([roof,door,ck,base,wl,wr]).export(f'{OUT}/tarlAI_assembly_preview_DO_NOT_PRINT.stl')
print(json.dumps({f:{'wt':bool(m.is_watertight),'ext':m.extents.round(2).tolist()} for f,m in files.items()}))
