"""PCB v1.2 MOCK: the draft placement, fully routed, so the board can be looked at and checked as a whole.

NOT FOR ORDERING: the MP1484EN holes come from a photo (IN/OUT and +/- unconfirmed) and the XT30 holes are not yet checked against
real parts. Once the owner has measured them: fix MP_PADS in draft_layout.py (and the XT30 footprint if needed),
re-run draft_layout.py and this script, then check everything four ways as for v1.1.

Steps (same as v1.0's pipeline):
  1. draft board -> copy without the ratsnest lines; net classes from the v1.1 project (BAT+ 1.5 mm, motors 1.2 mm,
     5 V / 3V3 1.0 mm, ground 0.8 mm, signals 0.3 mm);
  2. Freerouting (autorouter, Java) routes everything through a Specctra DSN file -> SES file;
  3. the routes are imported, ground pours go on both sides, ground stitching vias on a 4 mm grid, DRC.

Needs freerouting 1.9.0 (https://github.com/freerouting/freerouting/releases, freerouting-1.9.0.jar), java and
xvfb-run. Run from this folder:  python3 mock_route.py /path/to/freerouting-1.9.0.jar
"""
import math, os, shutil, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb'))
sys.path.insert(0, os.path.join(HERE, '..', 'pcb_v1.0'))
from ses_import import import_ses                                      # noqa: E402  (v1.0's SES reader)

JAR = sys.argv[1] if len(sys.argv) > 1 else 'freerouting.jar'
DRAFT = os.path.join(PCB, 'v1.2', 'draft', 'tarlAI_pcb_v1.2_draft.kicad_pcb')
OUT = os.path.join(PCB, 'v1.2', 'mock')
BOARD = os.path.join(OUT, 'tarlAI_pcb_v1.2_mock.kicad_pcb')
OX, OY, W, H = 100.0, 50.0, 70.0, 100.0
mm = pcbnew.FromMM
os.makedirs(OUT, exist_ok=True)

# ---------- 1. board + net classes ----------
shutil.copy(os.path.join(PCB, 'v1.1', 'kicad', 'tarlAI_pcb_v1.1.kicad_pro'), BOARD.replace('.kicad_pcb', '.kicad_pro'))
b = pcbnew.LoadBoard(DRAFT)
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Dwgs_User:
        b.Delete(d)                                                    # the ratsnest picture lines
pcbnew.SaveBoard(BOARD, b)
b = pcbnew.LoadBoard(BOARD)                                            # reload: now with the v1.1 net classes
# keep the router's tracks 0.6 mm away from the board edge (DRC wants 0.5 mm; Freerouting alone only keeps
# the normal 0.2 mm track gap). A thin ring of "no tracks / no vias" area, removed again after routing.
KEEP = 0.6
ring = []
for x0, y0, x1, y1 in ((0, 0, W, KEEP), (0, H - KEEP, W, H), (0, 0, KEEP, H), (W - KEEP, 0, W, H)):
    k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowCopperPour(False); k.SetDoNotAllowFootprints(False)
    k.SetLayerSet(pcbnew.LSET.AllCuMask())
    ol = k.Outline(); ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(mm(OX + x), mm(OY + y))
    b.Add(k); ring.append(k)
dsn, ses = BOARD.replace('.kicad_pcb', '.dsn'), BOARD.replace('.kicad_pcb', '.ses')
pcbnew.ExportSpecctraDSN(b, dsn)

# ---------- 2. autoroute ----------
log = os.path.join(OUT, 'freerouting.log')
with open(log, 'w') as f:
    subprocess.run(['timeout', '1500', 'xvfb-run', '-a', 'java', '-jar', JAR, '-de', dsn, '-do', ses,
                    '-mp', os.environ.get('PASSES', '60'), '-da'], stdout=f, stderr=subprocess.STDOUT)
if not os.path.exists(ses):
    raise SystemExit('Freerouting wrote no SES file, see ' + log)

# ---------- 3. import, pours, stitching vias ----------
nt, nv = import_ses(b, ses)
for k in ring:
    b.Remove(k)
gnd = b.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        ol.Append(mm(OX + x), mm(OY + y))
    z.SetLocalClearance(mm(0.4)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.6)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())

def solid(layer, x, y, r=1.2):
    """True if the ground pour on this layer covers the point and a ring of radius r around it."""
    polys = [z for z in b.Zones() if z.GetLayer() == layer][0].GetFilledPolysList(layer)
    pts = [(x, y)] + [(x + r * math.cos(a), y + r * math.sin(a)) for a in [i * math.pi / 4 for i in range(8)]]
    return all(polys.Contains(pcbnew.VECTOR2I(mm(OX + px), mm(OY + py))) for px, py in pts)
stitch = 0
for gx in [3 + i * 4.0 for i in range(17)]:
    for gy in [3 + j * 4.0 for j in range(25)]:
        if solid(pcbnew.F_Cu, gx, gy) and solid(pcbnew.B_Cu, gx, gy):
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(OX + gx), mm(OY + gy)))
            v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(gnd)
            b.Add(v); stitch += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
rpt = os.path.join(OUT, 'drc.rpt')
pcbnew.WriteDRCReport(b, rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
for f in (dsn, ses):
    os.remove(f)
print(f'routed: {nt} track pieces, {nv} vias; {stitch} stitching vias; DRC report {os.path.relpath(rpt, HERE)}')
