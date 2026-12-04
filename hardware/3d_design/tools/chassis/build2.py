import trimesh,numpy as np,asm,sys,json,os
from meshops import stretch, move
DW=float(sys.argv[1]) if len(sys.argv)>1 else 30.0   # extra width (mm)
OUT=sys.argv[2] if len(sys.argv)>2 else 'out2'
X1,X2=13.0,71.0          # cut planes: inside the screw ears/lugs/clips, outside every hole, window and text
h=DW/2
def widen(m):
    m=stretch(m,0,X2,h,+1); return stretch(m,0,X1,h,-1)
roof=widen(trimesh.load('Roof.stl'))
door=widen(trimesh.load('door_t.stl'))
ck  =widen(trimesh.load('cockpit_t.stl'))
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
