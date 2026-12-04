import trimesh,numpy as np,manifold3d as mf,asm,sec,sys,itertools
def M(m): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices,np.float32),tri_verts=np.asarray(m.faces,np.uint32)))
def load(d,names):
    P={k:trimesh.load(d+'/'+f) for k,f in names.items()}; P['base']=asm.base_to_asm(P['base']); return P
def holes(m,axis,val):
    out=[]
    for p in sec.section_polys(m,axis,val):
        for h in p.interiors:
            b=np.array(h.bounds); out.append(tuple(np.round([(b[0]+b[2])/2,(b[1]+b[3])/2,b[2]-b[0]],2)))
    return sorted(out)
def report(P,DH,DL):
    h=DL/2
    print(' base end holes (x,z,d) @y15 :',[x for x in holes(P['base'],1,15) if abs(abs(x[1])-(60.7+h))<0.5])
    print(' cockpit ear holes @y19   :',holes(P['cockpit'],1,19))
    print(' door ear holes @y19      :',holes(P['door'],1,19))
    print(' door top holes (x,y,d)   :',holes(P['door'],2,67+h))
    print(' roof tab holes (x,y,d)   :',holes(P['roof'],2,63+h))
    for a,b in itertools.combinations(P,2):
        v=(M(P[a])^M(P[b])).volume()
        if v>0.01: print(f'  overlap {a}-{b}: {v:.2f} mm^3')
    print(' total interior bbox:',np.round(trimesh.util.concatenate(list(P.values())).extents,1))
if __name__=='__main__':
    print('ORIGINAL'); report(load('.',{'roof':'Roof.stl','door':'Rear_door_ERC.stl','cockpit':'Front_Cockpit_V2_ERC_B.stl','base':'base_2.stl'}),0,0)
    DH,DL=float(sys.argv[1]),float(sys.argv[2])
    print('NEW'); report(load('out',{'roof':'tarlAI_Roof.stl','door':'tarlAI_Rear_door.stl','cockpit':'tarlAI_Front_Cockpit.stl','base':'tarlAI_base.stl'}),DH,DL)
