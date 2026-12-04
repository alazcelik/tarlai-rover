"""PCB v1.1, step 1: replace the battery XT60 (J6) with two flat solder pads for the battery wires.

Why: the battery lead is soldered straight to the board (2 wires) and the plug sits at the other end of that
lead, so the board does not need its own connector. The owner asked for pads WITHOUT holes, so they are surface
pads on the top copper (no drill), each as big as a fingertip so a thick wire is easy to solder. They sit at the
bottom edge of the board so the wires leave straight off the edge; copper may not come closer to the edge than
0.5 mm (board rule, and the fab mills the edge), so the pads stop 0.55 mm short of it.

How it connects (copper outside the battery area is not touched):
  - The existing 1.5 mm BAT+ and GND tracks on the bottom end where the XT60's pins were (y 84). They carry on,
    still on the bottom, straight down to just above the pads; there 3 vias each take them up to the pad (3 vias,
    because one 0.4 mm via is only good for about 1 A and the motors can pull several). Keeping the tracks on the
    bottom leaves the top clean for the logos above the pads.
  - Ground stitching vias that would land on or too near the new pads, tracks or vias are removed; the
    "BATTERY 2S" label becomes "BATTERY", upright between the two pads. Then the pours are refilled.

Run first, from this folder:  python3 battery_pads.py   (reads v1.0, writes v1.1; then run add_logos.py)
"""
import os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.0', 'kicad', 'tarlAI_pcb_v1.0.kicad_pcb'))
BOARD = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.1', 'kicad', 'tarlAI_pcb_v1.1.kicad_pcb'))
LIB = os.path.join(os.path.dirname(BOARD), 'tarlai.pretty')
OX, OY = 100.0, 50.0
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))   # board mm (from top-left corner) -> KiCad

# where things go (board mm). The XT60 pins were at x 46.25 (BAT+) and 53.45 (GND), y 84.
OLD_END_Y = 84.0                 # the existing bottom tracks end here
PAD_W, PAD_H = 3.6, 6.0          # 3.6 mm wide, 6 mm long along the wire
EDGE_GAP = 0.55                  # copper must stay >= 0.5 mm from the board edge (y = 100)
PAD_CY = 100.0 - EDGE_GAP - PAD_H / 2     # pads span y 93.45 ... 99.45
VIA_Y = PAD_CY - PAD_H / 2 - 0.95         # via row just above the pads (0.55 mm copper gap to the pad)
PADS = {'2': ('BAT+', 46.25), '1': ('GND', 53.45)}    # same pad numbers as the XT60 had: 1 = GND, 2 = BAT+
FP_X, FP_Y = 49.85, 84.0         # footprint origin: midway between the two pads, level with the vias

b = pcbnew.LoadBoard(SRC)
old = [f for f in b.GetFootprints() if f.GetReference() == 'J6']
if not old or old[0].GetValue() != 'XT60 male - battery':
    raise SystemExit('J6 in v1.0 is not the battery XT60: wrong source board')
b.Delete(old[0])

# ---------- the new footprint ----------
# KiCad 7 keeps footprint children relative to the footprint ("pos0"): set those, then move the whole footprint
# into place, which puts every pad, text and outline where it belongs.
def L(x, y): return pcbnew.VECTOR2I(mm(x - FP_X), mm(y - FP_Y))  # board mm -> relative to the footprint origin
fp = pcbnew.FOOTPRINT(b)
fp.SetFPID(pcbnew.LIB_ID('tarlai', 'Battery_2S_Wire_Pads_SMD'))
fp.SetReference('J6'); fp.Reference().SetVisible(False)
fp.SetValue('Battery wire pads'); fp.Value().SetLayer(pcbnew.F_Fab)   # name on the fab layer only, not printed
fp.SetAttributes(pcbnew.FP_SMD)
lset = pcbnew.LSET(); lset.AddLayer(pcbnew.F_Cu); lset.AddLayer(pcbnew.F_Mask)   # no paste: soldered by hand
for num, (net, x) in PADS.items():
    p = pcbnew.PAD(fp)
    p.SetNumber(num)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    p.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT); p.SetRoundRectRadiusRatio(0.15)
    p.SetSize(pcbnew.VECTOR2I(mm(PAD_W), mm(PAD_H)))
    p.SetLayerSet(lset)
    p.SetNet(b.FindNet(net))
    fp.Add(p)
    p.SetPos0(L(x, PAD_CY))
def silk(text, x, y, size):
    t = pcbnew.FP_TEXT(fp); t.SetText(text); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.18)); t.SetPos0(L(x, y))
    fp.Add(t)
silk('+', 43.2, PAD_CY, 1.8)                      # + left of the BAT+ pad, - right of the GND pad
silk('-', 56.5, PAD_CY, 1.8)
crt = pcbnew.FP_SHAPE(fp); crt.SetShape(pcbnew.SHAPE_T_RECT); crt.SetLayer(pcbnew.F_CrtYd); crt.SetWidth(mm(0.05))
crt.SetStart0(L(42.0, PAD_CY - PAD_H / 2 - 0.4)); crt.SetEnd0(L(57.6, 99.9))   # pads + the +/- marks
fp.Add(crt)
fp.SetPosition(P(FP_X, FP_Y))
for item in list(fp.Pads()) + list(fp.GraphicalItems()):
    item.SetDrawCoord()          # recompute board positions from the relative ones
b.Add(fp)

# ---------- stitching vias that would sit on / too near the new pads, tracks or vias (removed first) ----------
# keep-clear rectangles: each pad, each 1.5 mm bottom track from y 84 down to the via row, each row of 3 vias
CLEAR = []
for net, px in PADS.values():
    CLEAR.append((px - PAD_W / 2, PAD_CY - PAD_H / 2, px + PAD_W / 2, PAD_CY + PAD_H / 2))
    CLEAR.append((px - 0.75, OLD_END_Y, px + 0.75, PAD_CY))
    CLEAR.append((px - 1.65, VIA_Y - 0.75, px + 1.65, VIA_Y + 0.75))
removed = 0
for t in list(b.GetTracks()):
    if t.GetClass() != 'PCB_VIA' or t.GetWidth() != mm(0.8):
        continue
    x, y = t.GetPosition().x / 1e6 - OX, t.GetPosition().y / 1e6 - OY
    # via radius 0.4 + 0.5 mm gap: anything nearer is removed (even GND ones: keeps the pads and tracks clean)
    if any(x0 - 0.9 < x < x1 + 0.9 and y0 - 0.9 < y < y1 + 0.9 for x0, y0, x1, y1 in CLEAR):
        b.Delete(t); removed += 1

# ---------- bottom track down to the via row, 3 vias, short top track into the pad ----------
def track(net, layer, a, c, w=1.5):
    t = pcbnew.PCB_TRACK(b); t.SetLayer(layer); t.SetWidth(mm(w)); t.SetNet(b.FindNet(net))
    t.SetStart(P(*a)); t.SetEnd(P(*c)); b.Add(t)
for num, (net, x) in PADS.items():
    track(net, pcbnew.B_Cu, (x, OLD_END_Y), (x, VIA_Y))             # bottom: carry on down from the old pin spot
    for dx in (-1.25, 0, 1.25):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x + dx, VIA_Y)); v.SetWidth(mm(0.8)); v.SetDrill(mm(0.4))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):                         # a bar joining the 3 vias on both sides
        track(net, layer, (x - 1.25, VIA_Y), (x + 1.25, VIA_Y))
    track(net, pcbnew.F_Cu, (x, VIA_Y), (x, PAD_CY))                 # top: from the vias into the pad

# ---------- the "BATTERY 2S" label stands upright between the two pads ----------
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'BATTERY 2S':
        d.SetPosition(P(FP_X, PAD_CY))
        d.SetTextAngle(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        d.SetText('BATTERY')        # "BATTERY 2S" is too long to fit between the pads at the 0.8 mm minimum height
        d.SetTextSize(pcbnew.VECTOR2I(mm(0.9), mm(0.9))); d.SetTextThickness(mm(0.15))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
os.makedirs(LIB, exist_ok=True)
pcbnew.FootprintSave(LIB, fp)        # also keep the footprint in the project library
print(f'J6 is now 2 surface pads (BAT+ at x {PADS["2"][1]}, GND at x {PADS["1"][1]}, y {PAD_CY - PAD_H / 2}-{PAD_CY + PAD_H / 2}),'
      f' 6 vias added, {removed} stitching vias removed, ground pours refilled')
