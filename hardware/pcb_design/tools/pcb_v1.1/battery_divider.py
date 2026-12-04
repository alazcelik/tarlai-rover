"""PCB v1.1, step 2: battery-voltage divider into the ADS1115's free input A1.

Why: the MP1484EN regulators need at least ~7 V in, so the 2S pack (6.0-8.4 V) is only usable down to about 7 V.
With the battery voltage on A1 the code can warn (and park the robot) before the Pi browns out.

    BAT+ --- R1 22k ---+--- R2 10k --- GND        A1 = BAT+ / 3.2 (8.4 V -> 2.63 V, 6.0 V -> 1.88 V)
                       |                           well inside the ADS1115's +/-4.096 V range (gain 1)
                       +--- C3 100 nF --- GND      and below its 3.3 V supply; draws only 0.26 mA
                       |
                       +--> ADS1115 A1             code: battery_volts = A1_volts * 3.2

Parts: 2 ordinary 1/4 W resistors (1 %) lying flat and 1 ceramic disc capacitor, all through-hole.

Where: the free strip at the right edge between the soil socket (J2) and the servo regulator (U4), x 57-69,
y 47-60. R1 and R2 stand vertically side by side, C3 sits left of the ground track that runs down from J2.
The sense line runs on the BOTTOM side: straight down from A1 (U2 pad 3) and then right along y 48.84, under the
ADS1115 module, where the bottom copper is only ground pour. R1's other end takes BAT+ from the BAT+ track that
already runs along y 59 on the bottom. R2 and C3 reach ground through the pours. Ground stitching vias that would
sit too near the new pads or tracks are removed, then the pours are refilled. Nothing else is touched.

Run second, from this folder:  python3 battery_divider.py   (after connectors_xt30.py, before add_logos.py)
"""
import math, os, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.1', 'kicad', 'tarlAI_pcb_v1.1.kicad_pcb'))
LIB = '/usr/share/kicad/footprints'          # KiCad's own footprint library (apt package kicad-footprints)
OX, OY = 100.0, 50.0
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

A1 = (34.58, 40.0)          # U2 pad 3 (ADS1115 A1), unused until now
SENSE_Y = 48.84             # sense line height: halfway between two rows of stitching vias (y 47 and 51)
R_TOP, R_BOT = SENSE_Y, SENSE_Y + 10.16      # resistor pads (10.16 mm pitch); R_BOT = 59.0, level with BAT+
R1_X, R2_X, C3_X = 64.6, 67.9, 58.8
BAT_START = (58.5, 59.0)    # where the existing 1.5 mm BAT+ bottom track turns down to U4

b = pcbnew.LoadBoard(BOARD)
if any(f.GetReference() in ('R1', 'R2', 'C3') for f in b.GetFootprints()):
    raise SystemExit('the divider is already on the board: run connectors_xt30.py first (it rebuilds v1.1 from v1.0)')
net = pcbnew.NETINFO_ITEM(b, 'VBAT_SENSE'); b.Add(net)

def part(lib, name, ref, value, x, y, pads):
    fp = pcbnew.FootprintLoad(os.path.join(LIB, lib + '.pretty'), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(value)
    fp.Value().SetLayer(pcbnew.F_Fab)                       # the value is in the parts list, not printed
    fp.SetPosition(P(x, y))
    fp.SetOrientation(pcbnew.EDA_ANGLE(-90, pcbnew.DEGREES_T))   # pad 1 on top, pad 2 below it
    for p in fp.Pads():
        p.SetNet(b.FindNet(pads[p.GetNumber()]))
    b.Add(fp)
    return fp

def label(fp, x, y, angle):
    t = fp.Reference()
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); t.SetTextThickness(mm(0.15))
    t.SetPosition(P(x, y)); t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))

r1 = part('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', 'R1', '22k 1%', R1_X, R_TOP,
          {'1': 'VBAT_SENSE', '2': 'BAT+'})
r2 = part('Resistor_THT', 'R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal', 'R2', '10k 1%', R2_X, R_TOP,
          {'1': 'VBAT_SENSE', '2': 'GND'})
c3 = part('Capacitor_THT', 'C_Disc_D3.0mm_W1.6mm_P2.50mm', 'C3', '100nF', C3_X, SENSE_Y,
          {'1': 'VBAT_SENSE', '2': 'GND'})
label(r1, R1_X, R_TOP + 5.08, 90)            # inside the resistor's printed body outline
label(r2, R2_X, R_TOP + 5.08, 90)
label(c3, C3_X - 2.05, SENSE_Y + 1.25, 90)   # left of the capacitor

# new copper (all bottom side): sense line A1 -> down -> right through C3 and R1 to R2; BAT+ spur to R1
SEGS = [('VBAT_SENSE', 0.3, A1, (A1[0], SENSE_Y)),
        ('VBAT_SENSE', 0.3, (A1[0], SENSE_Y), (R2_X, SENSE_Y)),
        ('BAT+', 1.0, BAT_START, (R1_X, R_BOT))]

# ---------- stitching vias too near the new parts or tracks: removed first ----------
def seg_dist(px, py, a, c):
    ax, ay = a; cx, cy = c
    L2 = (cx - ax) ** 2 + (cy - ay) ** 2
    t = 0 if L2 == 0 else max(0, min(1, ((px - ax) * (cx - ax) + (py - ay) * (cy - ay)) / L2))
    return math.hypot(px - ax - t * (cx - ax), py - ay - t * (cy - ay))
KEEP = [(a, c, w / 2) for _, w, a, c in SEGS] + [            # (segment, half width) of every new thing
    ((R1_X, R_TOP), (R1_X, R_BOT), 0.8), ((R2_X, R_TOP), (R2_X, R_BOT), 0.8),   # pads + the body between them
    ((C3_X, SENSE_Y), (C3_X, SENSE_Y + 2.5), 0.8)]
removed = 0
for t in list(b.GetTracks()):
    if t.GetClass() != 'PCB_VIA' or t.GetWidth() != mm(0.8) or t.GetNetname() != 'GND':
        continue
    x, y = t.GetPosition().x / 1e6 - OX, t.GetPosition().y / 1e6 - OY
    # via radius 0.4 + 0.5 mm gap (more than the 0.3 mm rule, keeps it easy to solder)
    if any(seg_dist(x, y, a, c) < hw + 0.4 + 0.5 for a, c, hw in KEEP):
        b.Delete(t); removed += 1

for n, w, a, c in SEGS:
    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(mm(w)); t.SetNet(b.FindNet(n))
    t.SetStart(P(*a)); t.SetEnd(P(*c)); b.Add(t)

# A1 (U2 pad 3) joins the new net
for f in b.GetFootprints():
    if f.GetReference() == 'U2':
        for p in f.Pads():
            if p.GetNumber() == '3':
                p.SetNet(net)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(BOARD, b)
print(f'divider R1 22k / R2 10k / C3 100nF added, A1 -> VBAT_SENSE, {removed} stitching vias removed, pours refilled')
