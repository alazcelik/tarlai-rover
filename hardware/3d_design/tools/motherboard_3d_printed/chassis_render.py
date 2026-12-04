import sys,pickle,numpy as np,trimesh
sys.path.insert(0,'/home/claude/work')
import zr
from PIL import Image
OUT=sys.argv[1]
pcb,envm,parts,deck,spacers,pienv=pickle.load(open(OUT+'/chassis.pkl','rb'))
import asm
base=parts['base']
col=[[.8,.3,.3],[.6,.6,.6],[.6,.6,.6],[.3,.7,.3],[.2,.5,.8],[.92,.86,.6],[.55,.75,.95],[.95,.6,.2],[.4,.4,.4],[.35,.75,.45]]
show=[base,parts['wallL'],parts['wallR'],parts['cockpit'],parts['door'],pcb,envm,deck,spacers,pienv]
a=zr.raster(show,35,140,700,colors=col)
b=zr.raster(show[:9],60,170,700,colors=col)
c=zr.raster([base,parts['wallL'],parts['cockpit'],parts['door'],pcb,envm,deck,spacers,pienv,parts['roof']],0,90,700,colors=[col[0],col[1],col[3],col[4],col[5],col[6],col[7],col[8],col[9],[.85,.6,.35]])
Image.fromarray(np.hstack([a,b,c])).save(OUT+'/tarlAI_motherboard_in_chassis.png')
print('ok')
