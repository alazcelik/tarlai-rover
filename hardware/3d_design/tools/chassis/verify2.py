import trimesh,numpy as np,asm,sec,itertools,sys
from verify import M,holes
def load(d,names):
    P={k:trimesh.load(d+'/'+f) for k,f in names.items()}; P['base']=asm.base_to_asm(P['base']); return P
def rep(P,h):
    print(' base end holes y15      :',[x[:2] for x in holes(P['base'],1,15) if abs(abs(x[1])-60.7)<0.5 and x[2]>3.3])
    print(' cockpit ear holes y19   :',[x[:2] for x in holes(P['cockpit'],1,19)])
    print(' door ear holes y19      :',[x[:2] for x in holes(P['door'],1,19)])
    print(' base lug holes (x,y) z45:',[x[:2] for x in holes(P['base'],2,45)])
    print(' wall ear holes (x,y) z52:',[x[:2] for x in holes(P['wl'],2,52)]+[x[:2] for x in holes(P['wr'],2,52)])
    print(' door top / roof tabs    :',[x[:2] for x in holes(P['door'],2,67) if x[2]<4],[x[:2] for x in holes(P['roof'],2,63)])
    tot=0
    for a,b in itertools.combinations(P,2):
        v=(M(P[a])^M(P[b])).volume()
        if v>0.01: print(f'  overlap {a}-{b}: {v:.2f} mm^3')
    bb=trimesh.util.concatenate(list(P.values())).extents; print(' overall size (W,H,L):',np.round(bb,1))
print('ORIGINAL'); rep(load('.',{'roof':'Roof.stl','door':'Rear_door_ERC.stl','cockpit':'Front_Cockpit_V2_ERC_B.stl','base':'base_2.stl','wl':'Wall_Left_ERC.stl','wr':'Wall_Right_ERC.stl'}),0)
print('NEW'); rep(load('out2',{'roof':'tarlAI_Roof.stl','door':'tarlAI_Rear_door.stl','cockpit':'tarlAI_Front_Cockpit.stl','base':'tarlAI_base.stl','wl':'tarlAI_Wall_Left.stl','wr':'tarlAI_Wall_Right.stl'}),15)
