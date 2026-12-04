import trimesh,numpy as np,asm,sys,json
DH=float(sys.argv[1]) if len(sys.argv)>1 else 25.0   # extra height (mm)
DL=float(sys.argv[2]) if len(sys.argv)>2 else 30.0   # extra length (mm)
OUT=sys.argv[3] if len(sys.argv)>3 else 'out'
def stretch(m,axis,plane,delta,side=+1,tol=0.02):
    """move every vertex on `side` of plane by delta*side along axis; verify crossing faces are prismatic"""
    m=m.copy(); v=m.vertices
    s=(v[:,axis]-plane)*side>0
    cross=s[m.faces].any(1)&~s[m.faces].all(1)
    nmax=np.abs(m.face_normals[cross,axis]).max() if cross.any() else 0
    assert nmax<tol, f'non-prismatic faces crossing plane {plane} (axis {axis}): {nmax}'
    v=v.copy(); v[s,axis]+=delta*side; m.vertices=v; return m
def move(m,d):
    m=m.copy(); m.apply_translation(d); return m
# --- parts in assembly frame (y up, z = rover length, cockpit at -z) ---
roof=trimesh.load('Roof.stl'); door=trimesh.load('door_t.stl'); ck=trimesh.load('cockpit_t.stl')
base=asm.base_to_asm(trimesh.load('base_2.stl'))
# height
ck  =stretch(ck,1,23.45,DH)          # straight band between screw ears and lamp/camera holes
door=stretch(door,1,40.5,DH)         # solid band between window and lettering
roof=move(roof,[0,DH,0])
# length (split evenly fore/aft)
h=DL/2
ck  =move(ck,[0,0,-h]); door=move(door,[0,0,h])
roof=stretch(roof,2,15.0,h,+1); roof=stretch(roof,2,15.0-1e-6,h,-1)
base=stretch(base,2,55.5,h,+1); base=stretch(base,2,-56.0,h,-1)
parts={'Roof':roof,'Rear_door':door,'Front_Cockpit':ck,'base':base}
import os; os.makedirs(OUT,exist_ok=True)
# assembled preview copy
trimesh.util.concatenate(list(parts.values())).export(f'{OUT}/_assembly_preview.stl')
# export each part in its ORIGINAL file frame (undo assembly transform for base)
Tb=np.eye(4);Tb[:3,:3]=[[1,0,0],[0,0,1],[0,-1,0]];Tb[:3,3]=[-34,13.72,57.6]
b=base.copy(); b.apply_transform(np.linalg.inv(Tb))
names={'Roof':'tarlAI_Roof.stl','Rear_door':'tarlAI_Rear_door.stl','Front_Cockpit':'tarlAI_Front_Cockpit.stl','base':'tarlAI_base.stl'}
for k,m in [('Roof',roof),('Rear_door',door),('Front_Cockpit',ck),('base',b)]:
    m.export(f'{OUT}/{names[k]}')
print(json.dumps({k:{'wt':bool(m.is_watertight),'ext':m.extents.round(2).tolist()} for k,m in parts.items()}))
