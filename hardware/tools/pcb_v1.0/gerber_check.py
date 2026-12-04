"""Connectivity straight from the manufactured copper: rasterised F.Cu/B.Cu Gerbers + plated holes from the drill file."""
import re, sys, numpy as np
from PIL import Image
from scipy import ndimage
S='/tmp/claude-0/-home-claude/031fca3c-0e4a-5cac-adc0-dbfa16c31dd7/scratchpad'
PX=1016/25.4   # px per mm
lay={}
for n in ('F_Cu','B_Cu'):
    a=np.array(Image.open(f'{S}/cu_{n}.png').convert('L'))>128
    lab,cnt=ndimage.label(a); lay[n]=(a,lab)
# image origin: board x=0 at the edge line centre (edge line 0.1 mm wide -> image starts 0.05 mm left / above)
def pix(x,y): return int(round((x+0.05)*PX)), int(round((y+0.05)*PX))
# plated holes from the DRILL FILE (vias + component pads), in KiCad coords (100,50 offset; y negated)
holes=[]
for l in open('gerber/tarlAI_v1-PTH.drl'):
    m=re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)',l)
    if m: holes.append((float(m.group(1))-100, -float(m.group(2))-50))
par={}
def f(a):
    par.setdefault(a,a)
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def comp(layer,x,y):
    a,lab=lay[layer]; px,py=pix(x,y)
    # sample a small ring (hole centre is copper in Gerber, but be tolerant)
    for dx,dy in ((0,0),(6,0),(-6,0),(0,6),(0,-6)):
        v=lab[py+dy,px+dx]
        if v: return (layer,v)
    return None
bad_holes=0
for x,y in holes:
    cf,cb=comp('F_Cu',x,y),comp('B_Cu',x,y)
    if cf is None or cb is None: bad_holes+=1; continue
    par[f(cf)]=f(cb)
print('plated holes from drill file:',len(holes),'| holes without copper on a layer:',bad_holes)
# which pad sits where (positions from the board file, names from the module pinouts)
import json; PADS=json.load(open(sys.argv[1]))
groups={}
for name,(x,y) in PADS.items():
    c=comp('F_Cu',x,y) or comp('B_Cu',x,y)
    groups.setdefault(f(c) if c else ('NONE',name),set()).add(name)
json.dump([sorted(g) for g in groups.values()],open(f'{S}/gerber_groups.json','w'),indent=0)
print('copper groups containing pads:',len(groups))
