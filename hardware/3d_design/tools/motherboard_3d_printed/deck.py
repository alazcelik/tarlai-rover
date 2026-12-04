"""Universal Pi deck: Pi 3/4/5 (58x49 holes) and Pi Zero (58x23) share the GPIO-side holes."""
import sys, numpy as np, trimesh, manifold3d as mf
sys.path.insert(0,'/home/claude/work')
from shapely.geometry import box, Point, LineString
from shapely.ops import unary_union
import gen
OUT=sys.argv[1]
# local print frame: X = chassis z + 46, Y = chassis x - 6, Z up (deck bottom on the bed)
DX,DY,DT=100.0,70.0,3.0
SPACER_H=22.0; BOSS_H=5.0; BOSS_D=6.0; PILOT=2.2; M3C=3.4
BOLTS=[(7.5,7.5),(84.5,7.5),(7.5,64.5),(84.5,64.5)]          # = motherboard M3 holes
HZ=[17.5,75.5]                                               # 58 mm apart along the Pi's long edge
HY_SHARED=57.5; HY_PI4=HY_SHARED-49; HY_ZERO=HY_SHARED-23    # GPIO side shared
PI4=(14,5,99,61); ZERO=(14,31,79,61)                          # board outlines (X0,Y0,X1,Y1)
plate=box(0,0,DX,DY).buffer(-4).buffer(4,resolution=16)
# lightening / airflow windows away from bosses and bolts
keep=unary_union([Point(x,y).buffer(7) for x,y in BOLTS]+[Point(x,y).buffer(6) for x in HZ for y in (HY_SHARED,HY_PI4,HY_ZERO)])
wins=[box(25,14,67,28),box(25,40,67,50),box(84,16,95,56)]
wins=[w.buffer(-2).buffer(2).difference(keep.buffer(2)) for w in wins]
m=gen.M(plate.difference(unary_union(wins)),0,DT)
for x in HZ:
    for y in (HY_SHARED,HY_PI4,HY_ZERO): m=m+gen.M(Point(x,y).buffer(BOSS_D/2,resolution=40),DT-0.01,DT+BOSS_H)
holes=unary_union([Point(x,y).buffer(M3C/2,resolution=32) for x,y in BOLTS]+[Point(x,y).buffer(PILOT/2,resolution=24) for x in HZ for y in (HY_SHARED,HY_PI4,HY_ZERO)])
m=m-gen.M(holes,-1,DT+BOSS_H+1)
# engraved guides on top: board outlines, GPIO bar, text
art=[box(*PI4).exterior.buffer(0.3),box(*ZERO).exterior.buffer(0.3),
     box(21.1,HY_SHARED-2.6,71.9,HY_SHARED+2.6).exterior.buffer(0.3)]
for t,x,y,s in [('PIN 1',24.5,52.6,2.0),('GPIO header',46.5,52.6,2.0),('Pi 3 / 4 / 5',46.5,9.0,3.0),('Pi Zero',46.5,35.0,3.0),
                ('RIBBON EXITS THIS SIDE  >>>',50,66.6,2.2),('tarlAI Pi deck',89.5,10.5,2.0)]:
    art.append(gen.text_poly(t,s,x,y))
art=unary_union(art).difference(unary_union(wins).buffer(0.8)).difference(holes.buffer(3.2)).intersection(plate.buffer(-1))
m=m-gen.M(art,DT-0.5,DT+0.01)
g=m.to_mesh64(); deck=trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False)
deck.export(OUT+'/tarlAI_pi_deck.stl')
sp=gen.M(Point(0,0).buffer(3.5,resolution=40).difference(Point(0,0).buffer(M3C/2,resolution=32)),0,SPACER_H)
g=sp.to_mesh64(); spacer=trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False)
spacer.export(OUT+'/tarlAI_pi_deck_spacer_x4.stl')
print('deck',deck.is_watertight,deck.extents.round(2),'spacer',spacer.is_watertight,spacer.extents.round(2))
