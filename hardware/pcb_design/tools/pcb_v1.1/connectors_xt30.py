"""PCB v1.1, step 1: all three XT60s -> plain XT30s standing upright at the bottom edge.

Why: the owner's request. XT60 is overkill here and wastes room: a TT motor pulls well under 1 A (stall ~1.5 A),
the whole robot a few amps, and an XT30 is rated 15 A+ (Robocombo lists 30 A). They use the ordinary XT30 cable
connectors (Robocombo "XT30 Li-Po Konnektor Takim": male 12 x 11 x 6 mm, female 13 x 11 x 6 mm, contacts 2 x 6 mm),
soldered straight into the board standing up, so the plugs go in from ABOVE. KiCad's own footprints for exactly
that connector are used (AMASS XT30U, "vertical cable" version): pins 5 mm apart, 2.7 mm plated holes so the
solder cups drop in, body 10.2 x 5.2 mm (both match the XT30 drawing). Each one sits right at the bottom edge: pin
row at y 97, plastic body reaching to y 99.65 (edge at 100), copper 1 mm from the edge (rule: at least 0.5 mm).

  J6 battery     = XT30 MALE on the board (the battery lead gets the female: a live battery plug must never have
                   bare pins), pins x 47.35 (BAT+) and 52.35 (GND)
  J7 left motor  = XT30 FEMALE on the board (motor lead gets a male), pins x 13 (AO2) and 18 (AO1)
  J8 right motor = XT30 FEMALE on the board,                         pins x 29 (BO1) and 34 (BO2)

XT30s are D-shaped, so the battery plug only fits one way round; the + and - next to each connector are printed.
Which wire of a motor goes where only sets its direction (INVERT_LEFT / INVERT_RIGHT in the code), so the motor pins
are chosen so no tracks cross.

Copper: the tracks of v1.0 are kept up to where they bent into the XT60 pins and are only extended straight down
into the XT30 pins (battery: 1.5 mm on the bottom; motors: 1.2 mm, left on the top, right on the bottom as before).
Ground stitching vias that would land on the new pins or tracks are removed; the pours are refilled.

Run first, from this folder:  python3 connectors_xt30.py   (reads v1.0, writes v1.1; then battery_divider.py)
"""
import math, os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.0', 'kicad', 'tarlAI_pcb_v1.0.kicad_pcb'))
BOARD = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.1', 'kicad', 'tarlAI_pcb_v1.1.kicad_pcb'))
LIB = '/usr/share/kicad/footprints/Connector_AMASS.pretty'      # apt package kicad-footprints
OX, OY = 100.0, 50.0
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
def XY(v): return (v.x / 1e6 - OX, v.y / 1e6 - OY)

PIN_Y = 97.0     # pin row. Footprint: body +/-2.6 mm around it (to y 99.65), pads 4 mm round (to y 99.0)
# ref: (footprint, x of pad 1, value, {pad: net}). Each is turned 180 degrees, so pad 2 is 5 mm LEFT of pad 1
# (and the footprint's printed "-" ends up right of pad 1, "+" left of pad 2).
CONN = {
    'J6': ('AMASS_XT30U-M_1x02_P5.0mm_Vertical', 52.35, 'XT30 male - battery', {'1': 'GND', '2': 'BAT+'}),
    'J7': ('AMASS_XT30U-F_1x02_P5.0mm_Vertical', 18.0, 'XT30 female - left motor', {'1': 'MOT_L1', '2': 'MOT_L2'}),
    'J8': ('AMASS_XT30U-F_1x02_P5.0mm_Vertical', 34.0, 'XT30 female - right motor', {'1': 'MOT_R2', '2': 'MOT_R1'}),
}
# new track pieces: from where the v1.0 track bent toward the XT60 pin, down into the XT30 pin
NEW = [('BAT+', pcbnew.B_Cu, 1.5, [(46.25, 84.0), (46.25, 93.5), (47.35, 94.6), (47.35, PIN_Y)]),
       ('GND', pcbnew.B_Cu, 1.5, [(53.45, 84.0), (53.45, 93.5), (52.35, 94.6), (52.35, PIN_Y)]),
       ('MOT_L1', pcbnew.F_Cu, 1.2, [(17.5, 80.5), (18.0, 81.0), (18.0, PIN_Y)]),
       ('MOT_L2', pcbnew.F_Cu, 1.2, [(14.0, 80.5), (13.0, 81.5), (13.0, PIN_Y)]),
       ('MOT_R1', pcbnew.B_Cu, 1.2, [(26.75, 80.0), (29.0, 82.25), (29.0, PIN_Y)]),
       ('MOT_R2', pcbnew.B_Cu, 1.2, [(31.0, 76.5), (34.0, 79.5), (34.0, PIN_Y)])]
# labels: just above each connector (the old ones sat above the tall XT60s)
LABELS = {'BATTERY 2S': (49.85, 92.9), 'MOTOR LEFT': (15.5, 92.9), 'MOTOR RIGHT': (31.5, 92.9)}

b = pcbnew.LoadBoard(SRC)
old = {f.GetReference(): f for f in b.GetFootprints() if f.GetReference() in CONN}
if len(old) != 3 or any(not f.GetValue().startswith('XT60') for f in old.values()):
    raise SystemExit('J6/J7/J8 in v1.0 are not the three XT60s: wrong source board')
for f in old.values():
    b.Delete(f)

# the motor track pieces that ran into the XT60 pins (everything of a motor net below y 80.6)
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_TRACK' and t.GetNetname().startswith('MOT_') and \
            max(XY(t.GetStart())[1], XY(t.GetEnd())[1]) > 80.6:
        b.Delete(t)

new_fp = []
for ref, (name, x1, value, nets) in CONN.items():
    fp = pcbnew.FootprintLoad(LIB, name)
    fp.SetFPID(pcbnew.LIB_ID('Connector_AMASS', name))
    fp.SetReference(ref); fp.Reference().SetVisible(False)    # the label above it says what it is
    fp.SetValue(value); fp.Value().SetLayer(pcbnew.F_Fab)
    fp.SetPosition(P(x1, PIN_Y))
    fp.SetOrientation(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T))
    for p in fp.Pads():
        p.SetNet(b.FindNet(nets[p.GetNumber()]))
    b.Add(fp); new_fp.append(fp)

# ---------- stitching vias too near the new pins or tracks ----------
def seg_dist(px, py, a, c):
    (ax, ay), (cx, cy) = a, c
    L2 = (cx - ax) ** 2 + (cy - ay) ** 2
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * (cx - ax) + (py - ay) * (cy - ay)) / L2))
    return math.hypot(px - ax - t * (cx - ax), py - ay - t * (cy - ay))
keep = [(XY(p.GetPosition()), XY(p.GetPosition()), p.GetSize().x / 2e6) for f in new_fp for p in f.Pads()]
for _, _, w, pts in NEW:
    keep += [(a, c, w / 2) for a, c in zip(pts, pts[1:])]
removed = 0
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND' and t.GetWidth() == mm(0.8):
        x, y = XY(t.GetPosition())
        # via radius 0.4 + 0.5 mm gap
        if any(seg_dist(x, y, a, c) < r + 0.4 + 0.5 for a, c, r in keep):
            b.Delete(t); removed += 1

for net, layer, w, pts in NEW:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetLayer(layer); t.SetWidth(mm(w)); t.SetNet(b.FindNet(net))
        t.SetStart(P(*a)); t.SetEnd(P(*c)); b.Add(t)

for d in b.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and d.GetText() in LABELS:
        d.SetPosition(P(*LABELS[d.GetText()]))

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
print(f'J6 battery XT30 male, J7/J8 motor XT30 female, upright at the bottom edge (pins y {PIN_Y}); '
      f'{removed} stitching vias removed, pours refilled')
