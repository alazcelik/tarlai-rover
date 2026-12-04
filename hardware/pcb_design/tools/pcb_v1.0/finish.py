import pcbnew, sys
OX,OY,W,H=100.0,50.0,70.0,100.0
mm=pcbnew.FromMM
b=pcbnew.LoadBoard('tarlai.kicad_pcb')
from ses_import import import_ses; print('tracks,vias',import_ses(b,'tarlai.ses'))
gnd=b.FindNet('GND')
for layer in (pcbnew.F_Cu,pcbnew.B_Cu):
    z=pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    ol=z.Outline(); ol.NewOutline()
    for x,y in ((0.3,0.3),(W-0.3,0.3),(W-0.3,H-0.3),(0.3,H-0.3)): ol.Append(mm(OX+x),mm(OY+y))
    z.SetLocalClearance(mm(0.4)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.6))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard('tarlai_routed.kicad_pcb',b)
pcbnew.WriteDRCReport(b,'drc.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)

# ---- ground stitching vias: wherever both layers have solid ground copper with margin ----
import math
def solid(layer,x,y,r=1.2):
    polys=None
    for z in b.Zones():
        if z.GetLayer()==layer and z.GetNetname()=='GND': polys=z.GetFilledPolysList(layer)
    pts=[(x,y)]+[(x+r*math.cos(a),y+r*math.sin(a)) for a in [i*math.pi/4 for i in range(8)]]
    return all(polys.Contains(pcbnew.VECTOR2I(mm(OX+px),mm(OY+py))) for px,py in pts)
added=0
for gx in [3+i*4.0 for i in range(17)]:
    for gy in [3+j*4.0 for j in range(25)]:
        if solid(pcbnew.F_Cu,gx,gy) and solid(pcbnew.B_Cu,gx,gy):
            v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(OX+gx),mm(OY+gy))); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4))
            v.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); v.SetNet(gnd); b.Add(v); added+=1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard('tarlai_routed.kicad_pcb',b)
pcbnew.WriteDRCReport(b,'drc.rpt',pcbnew.EDA_UNITS_MILLIMETRES,True)
print('stitching vias',added)
