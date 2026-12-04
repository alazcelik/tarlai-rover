import trimesh,numpy as np,asm,itertools,sys
from verify import M,holes
d=sys.argv[1]; DH=float(sys.argv[2])
P={k:trimesh.load(d+'/'+f) for k,f in {'roof':'tarlAI_Roof.stl','door':'tarlAI_Rear_door.stl','cockpit':'tarlAI_Front_Cockpit.stl','base':'tarlAI_base.stl','wl':'tarlAI_Wall_Left.stl','wr':'tarlAI_Wall_Right.stl'}.items()}
P['base']=asm.base_to_asm(P['base'])
print(' base end holes y15      :',[x[:2] for x in holes(P['base'],1,15) if abs(abs(x[1])-60.7)<0.5 and x[2]>3.3])
print(' cockpit ear holes y19   :',[x[:2] for x in holes(P['cockpit'],1,19)])
print(' door ear holes y19      :',[x[:2] for x in holes(P['door'],1,19)])
print(' base lug holes z45      :',[x[:2] for x in holes(P['base'],2,45)])
print(' wall ear holes z52      :',[x[:2] for x in holes(P['wl'],2,52)]+[x[:2] for x in holes(P['wr'],2,52)])
print(' door top holes          :',[x[:2] for x in holes(P['door'],2,67) if x[2]<4])
print(' roof tab holes          :',[x[:2] for x in holes(P['roof'],2,63)])
for a,b in itertools.combinations(P,2):
    v=(M(P[a])^M(P[b])).volume()
    if v>0.01: print(f'  overlap {a}-{b}: {v:.2f} mm^3')
print(' overall (W,H,L):',np.round(trimesh.util.concatenate(list(P.values())).extents,1))
# interior free box between walls / above base / below roof
