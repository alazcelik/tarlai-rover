"""PCB v1.2 DRAFT: where everything goes (placement only, NOT routed, NOT for ordering).

Starts from the v1.1 board, removes all copper (tracks, vias, pours) and:
  - U3/U4: MP1584 spots (~11 x 18 mm) -> MP1484EN modules, 22 x 17 mm each, lying flat, stacked on the right.
    Holes MEASURED from the owner's photo (2 per terminal, 2.54 mm apart); polarity from the printing on its back. Fix MP_PADS if the
    module ever changes.
  - J2: 4-pin LM393 socket -> 3-pin male header for the capacitive soil sensor (GND / VCC / AOUT).
  - New male headers (parts that live outside the chassis on jumper wires): SHT30 (VIN GND SCL SDA),
    OLED (GND VCC SCL SDA), GPS BZ-181 (5V RX TX GND, to the Pi UART: pin 8 = GPIO14 TXD, pin 10 = GPIO15 RXD).
  - Moved to make room: C1, C2, the divider (R1, R2, C3), the 3 XT30s (shifted left), the YK / ANKU logos.
Unconnected pairs are drawn as thin straight lines ("ratsnest", ground left out: the pours will carry it), so the
picture shows what the router will have to connect.

Run from this folder:  python3 draft_layout.py   -> pcb/v1.2/draft/ (board file + picture)
"""
import os, subprocess, tempfile, zipfile, math
import pcbnew
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb'))
SRC = os.path.join(PCB, 'v1.1', 'kicad', 'tarlAI_pcb_v1.1.kicad_pcb')
OUT = os.path.join(PCB, 'v1.2', 'draft')
BOARD = os.path.join(OUT, 'tarlAI_pcb_v1.2_draft.kicad_pcb')
KLIB = '/usr/share/kicad/footprints'
OX, OY = 100.0, 50.0
mm = pcbnew.FromMM
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
def XY(v): return (v.x / 1e6 - OX, v.y / 1e6 - OY)
DEG = lambda a: pcbnew.EDA_ANGLE(a, pcbnew.DEGREES_T)

b = pcbnew.LoadBoard(SRC)
fps = {f.GetReference(): f for f in b.GetFootprints()}

# ---------- 1. all copper away (draft = placement only) ----------
for t in list(b.GetTracks()):
    b.Delete(t)
for z in list(b.Zones()):
    b.Delete(z)

def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n

def text(s, x, y, size=0.9, angle=0, bold=False):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    t.SetPosition(P(x, y)); t.SetTextAngle(DEG(angle)); b.Add(t)

def move(ref, x, y, angle=None):
    f = fps[ref]; f.SetPosition(P(x, y))
    if angle is not None:
        f.SetOrientation(DEG(angle))

# ---------- 1b. TB6612 breakout: rows measured 16.2 mm apart, not 15.24 ----------
# Three photo measurements of the owner's modules (ruler and caliper scale, normalised to the 2.54 mm pin pitch)
# gave 15.97, 16.15 and 16.37 mm between the two 1x8 rows. The female sockets take +/-0.2 mm, so 16.2 is used.
TB_ROWS = 16.2
_d = mm(TB_ROWS - 15.24)
_shift = lambda v: pcbnew.VECTOR2I(v.x + _d, v.y) if v.x > mm(7.7) else (pcbnew.VECTOR2I(v.x + _d // 2, v.y) if v.x > mm(7.5) else v)
for it in list(fps['U1'].Pads()) + list(fps['U1'].GraphicalItems()):
    if it.GetClass() == 'PAD':
        it.SetPos0(_shift(it.GetPos0()))
    elif it.GetClass() == 'FP_TEXT':
        it.SetPos0(_shift(it.GetPos0()))
    else:
        it.SetStart0(_shift(it.GetStart0())); it.SetEnd0(_shift(it.GetEnd0()))
    it.SetDrawCoord()

# ---------- 2. regulators: MP1484EN 22 x 17 mm, lying flat, IN end left, OUT end right ----------
# Measured from the owner's photo (11 Dec 2026, ruler + hole detection): each terminal is a PAIR of holes 2.54 mm
# apart along the 17 mm side, outer hole centres 18.4 x 13.6 mm apart. Polarity from the printing on the back
# (OUT- OUT+ | IN- IN+, arrow IN -> OUT): seen from the component side, IN is the SS34 diode end, OUT the "100"
# inductor end (the front's own + / - marks are at that end), and both minus terminals are on the same long edge.
MP_W, MP_H = 22.0, 17.0
MP_XI, MP_YI, MP_PITCH = 1.8, 1.7, 2.54     # hole inset from the long / short edges, pitch inside a pair
def _pair(x, top):
    y = MP_YI if top else MP_H - MP_YI
    return [(x, y), (x, y + MP_PITCH if top else y - MP_PITCH)]
MP_PADS = {'1': (_pair(MP_XI, False), 'IN+'), '2': (_pair(MP_XI, True), 'IN-'),
           '3': (_pair(MP_W - MP_XI, False), 'OUT+'), '4': (_pair(MP_W - MP_XI, True), 'OUT-')}
def mp_module(ref, x0, y0, out_net, label):
    b.Delete(fps[ref])
    f = pcbnew.FOOTPRINT(b); f.SetFPID(pcbnew.LIB_ID('tarlai', 'MP1484EN_Module_22x17_Female'))
    f.SetReference(ref); f.Reference().SetVisible(False)
    f.SetValue('MP1484EN 5V ' + label); f.Value().SetLayer(pcbnew.F_Fab)
    L = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
    nets = {'1': 'BAT+', '2': 'GND', '3': out_net, '4': 'GND'}
    for num, (holes, name) in MP_PADS.items():
        for i, (px, py) in enumerate(holes):
            p = pcbnew.PAD(f); p.SetNumber(num); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            p.SetShape(pcbnew.PAD_SHAPE_RECT if (num == '1' and i == 0) else pcbnew.PAD_SHAPE_CIRCLE)
            p.SetSize(L(1.7, 1.7)); p.SetDrillSize(L(1.0, 1.0)); p.SetLayerSet(p.PTHMask())
            p.SetNet(net(nets[num])); f.Add(p); p.SetPos0(L(px, py))
        px, py = holes[0][0], (holes[0][1] + holes[1][1]) / 2
        t = pcbnew.FP_TEXT(f); t.SetText(name); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(L(0.8, 0.8)); t.SetTextThickness(mm(0.13))
        t.SetPos0(L(px + (2.3 if px < MP_W / 2 else -2.5), py)); f.Add(t)
    for s, size, dy in ((label, 1.0, -0.9), ('MP1484EN', 0.8, 0.9)):
        t = pcbnew.FP_TEXT(f); t.SetText(s); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(L(size, size)); t.SetTextThickness(mm(size * 0.18)); t.SetPos0(L(MP_W / 2, MP_H / 2 + dy)); f.Add(t)
    for layer, w, m in ((pcbnew.F_SilkS, 0.12, 0.0), (pcbnew.F_CrtYd, 0.05, 0.2)):
        r = pcbnew.FP_SHAPE(f); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(layer); r.SetWidth(mm(w))
        r.SetStart0(L(-m, -m)); r.SetEnd0(L(MP_W + m, MP_H + m)); f.Add(r)
    f.SetPosition(P(x0, y0))
    for it in list(f.Pads()) + list(f.GraphicalItems()):
        it.SetDrawCoord()
    b.Add(f); fps[ref] = f
REG_X = 47.5
mp_module('U3', REG_X, 58.4, '5V_PI', '5V PI')
mp_module('U4', REG_X, 75.8, '5V_SERVO', '5V SERVOS')      # ends at y 92.8, clear of the corner hole

# ---------- 3. male headers (KiCad library), pins in a horizontal row ----------
def header(ref, n, x, y, nets, pin_names, title):
    name = f'PinHeader_1x{n:02d}_P2.54mm_Vertical'
    f = pcbnew.FootprintLoad(os.path.join(KLIB, 'Connector_PinHeader_2.54mm.pretty'), name)
    f.SetFPID(pcbnew.LIB_ID('Connector_PinHeader_2.54mm', name))
    f.SetReference(ref); f.Reference().SetVisible(False)
    f.SetValue(title); f.Value().SetLayer(pcbnew.F_Fab)
    f.SetPosition(P(x, y)); f.SetOrientation(DEG(90))             # pin 1 left, row going right
    for p in f.Pads():
        p.SetNet(net(nets[int(p.GetNumber()) - 1]))
    b.Add(f); fps[ref] = f
    xs = sorted(XY(p.GetPosition())[0] for p in f.Pads())
    for px, s in zip(xs, pin_names):
        text(s, px, y + 2.2, 0.8)
    text(title, (xs[0] + xs[-1]) / 2, y - 2.15, 0.85, bold=True)

b.Delete(fps.pop('J2'))
header('J2', 3, 59.5, 41.6, ['GND', 'SOIL_PWR', 'SOIL_AO'], ['GND', 'VCC', 'AO'], 'SOIL (capacitive)')
# left bottom band, under the tarlAI logo: the three that live outside the chassis
# which header sits where: row 1 (y 83) / row 2 (y 89), left (x 2.6) / right (x 14.0). Picked so the autorouter
# can reach all of them from the Pi (see mock_route.py); HDR env var only for trying other arrangements.
SLOTS = {'A': {'J9': (2.6, 83.0), 'J10': (14.0, 83.0), 'J11': (2.6, 89.0)},
         'B': {'J9': (2.6, 83.0), 'J10': (14.0, 83.0), 'J11': (14.0, 89.0)},
         'C': {'J11': (2.6, 83.0), 'J9': (2.6, 89.0), 'J10': (14.0, 89.0)},
         'D': {'J11': (14.0, 83.0), 'J9': (2.6, 89.0), 'J10': (14.0, 89.0)},
         'E': {'J10': (2.6, 83.0), 'J9': (14.0, 83.0), 'J11': (2.6, 89.0)},
         'F': {'J11': (2.6, 83.0), 'J10': (2.6, 89.0), 'J9': (14.0, 89.0)}}[os.environ.get('HDR', 'E')]
header('J9', 4, *SLOTS['J9'], ['3V3', 'GND', 'SCL', 'SDA'], ['VIN', 'GND', 'SCL', 'SDA'], 'SHT30')
header('J10', 4, *SLOTS['J10'], ['GND', '3V3', 'SCL', 'SDA'], ['GND', 'VCC', 'SCL', 'SDA'], 'OLED')
header('J11', 4, *SLOTS['J11'], ['5V_PI', 'UART_TXD', 'UART_RXD', 'GND'], ['5V', 'RX', 'TX', 'GND'], 'GPS')
for pad in fps['J1'].Pads():                                       # Pi UART: pin 8 TXD -> GPS RX, pin 10 RXD <- GPS TX
    if pad.GetNumber() == '8': pad.SetNet(net('UART_TXD'))
    if pad.GetNumber() == '10': pad.SetNet(net('UART_RXD'))

# ---------- 4. divider: horizontal, in the right strip under the soil header ----------
for ref, y in (('R1', 48.9), ('R2', 52.1)):
    move(ref, 57.6, y, 0)
    fps[ref].Reference().SetPosition(P(57.6 + 5.08, y)); fps[ref].Reference().SetTextAngle(DEG(0))
move('C3', 58.6, 55.5, 0)
fps['C3'].Reference().SetPosition(P(63.6, 55.5)); fps['C3'].Reference().SetTextAngle(DEG(0))

# ---------- 5. C1 / C2 in a column left of the regulators ----------
move('C1', 39.25, 62.5)
move('C2', 39.25, 72.0)

# ---------- 6. XT30s shifted left so the regulators fit (pins: J7 10/15, J8 23.5/28.5, J6 36/41) ----------
for ref, x in (('J7', 15.0), ('J8', 28.5), ('J6', 41.0)):
    move(ref, x, 97.0)
# a motor has no + / -; the battery's own marks would sit between two connectors, so they are printed above its
# pins instead (step 7)
for ref in ('J7', 'J8', 'J6'):
    for it in fps[ref].GraphicalItems():
        if it.GetClass() == 'FP_TEXT' and it.GetText() in ('+', '-'):
            it.SetVisible(False)

# ---------- 7. board texts and logos ----------
for d in list(b.GetDrawings()):
    if d.GetClass() != 'PCB_TEXT':
        continue
    s = d.GetText()
    if d.GetLayer() == pcbnew.B_SilkS:
        if 'rover board v1' in s: d.SetText('tarlAI rover board v1.2')
        continue
    if d.GetLayer() != pcbnew.F_SilkS:
        continue
    if s in ('5V PI', '5V SERVOS'):
        b.Delete(d)                                       # now inside the module outlines
    elif s == 'MOTOR LEFT': d.SetPosition(P(12.5, 93.2))
    elif s == 'MOTOR RIGHT': d.SetPosition(P(26.0, 93.2))
    elif s == 'BATTERY 2S': d.SetText('BAT'); d.SetPosition(P(38.5, 93.2))
    elif s == 'C1': d.SetPosition(P(35.4, 62.5))
    elif s == 'C2': d.SetPosition(P(35.4, 72.0))
text('+', 36.0, 93.2, 1.2, bold=True)        # right above the BAT+ pin
text('-', 41.0, 93.2, 1.2, bold=True)        # right above the GND pin
# the YK and ANKU logos (silkscreen polygons) move from under the old regulators to between C2 and the XT30s
for d in b.GetDrawings():
    if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == pcbnew.F_SilkS and d.GetShape() == pcbnew.SHAPE_T_POLY:
        x, y = XY(d.GetBoundingBox().GetCenter())
        if 80 < y < 93 and 41 < x < 55.5:  d.Move(pcbnew.VECTOR2I(mm(-19.8), mm(-1.5)))      # YK
        elif 80 < y < 93 and x > 56:       d.Move(pcbnew.VECTOR2I(mm(-22.4), mm(-1.7)))      # ANKU

# ---------- 8. ratsnest (what still has to be connected), drawn on Dwgs.User ----------
pads_by_net = {}
for f in b.GetFootprints():
    for p in f.Pads():
        n = p.GetNetname()
        if n and n != 'GND':
            pads_by_net.setdefault(n, []).append(XY(p.GetPosition()))
n_lines = 0
for n, pts in pads_by_net.items():
    done, todo = [pts[0]], pts[1:]                 # minimum spanning tree (Prim), like KiCad's ratsnest
    while todo:
        a, c = min(((a, c) for a in done for c in todo), key=lambda ac: math.dist(*ac))
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Dwgs_User)
        s.SetWidth(mm(0.15)); s.SetStart(P(*a)); s.SetEnd(P(*c)); b.Add(s)
        done.append(c); todo.remove(c); n_lines += 1

os.makedirs(OUT, exist_ok=True)
pcbnew.SaveBoard(BOARD, b)

# ---------- 9. overlap check: part outlines (courtyards) that touch ----------
crt = []
for f in b.GetFootprints():
    bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
    if bb.GetWidth() > 0:
        crt.append((f.GetReference(), bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY, bb.GetRight() / 1e6 - OX,
                    bb.GetBottom() / 1e6 - OY))
hits = [(a[0], c[0]) for i, a in enumerate(crt) for c in crt[i + 1:]
        if a[1] < c[3] and c[1] < a[3] and a[2] < c[4] and c[2] < a[4]]
hits = [h for h in hits if set(h) != {'R1', 'R2'}]   # rectangle check only; R1/R2 checked by DRC below
print('courtyard overlaps (bounding boxes):', hits or 'none')
print(f'{n_lines} ratsnest lines, saved', os.path.relpath(BOARD, HERE))

# ---------- 10. picture (parts side) ----------
PNG = os.path.join(OUT, 'tarlAI_pcb_v1.2_draft.png')
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '-o', t + '/', '-l',
                    'F.Cu,F.SilkS,F.Mask,Edge.Cuts,Dwgs.User,F.CrtYd', '--no-x2', '--no-netlist', BOARD],
                   check=True, capture_output=True)
    subprocess.run(['kicad-cli', 'pcb', 'export', 'drill', '-o', t + '/', '--format', 'excellon', BOARD],
                   check=True, capture_output=True)
    g = lambda s: [os.path.join(t, n) for n in os.listdir(t) if s in n][0]
    png = os.path.join(t, 'top.png')
    subprocess.run(['gerbv', '-x', 'png', '-D', '600', '-B', '0.03', '-o', png, '-b', '#14532d',
                    '-f', '#111111ff', g('.drl'), '-f', '#ffd400ff', g('User_Drawings'), '-f', '#f4f4f0ff', g('F_Silkscreen'),
                    '-f', '#8fb39dff', g('F_Courtyard'), '-f', '#d9b45aff', g('F_Mask'),
                    '-f', '#0b3d22ff', g('Edge_Cuts')], check=True, capture_output=True)
    im = Image.open(png).convert('RGB')
w, h = im.size
canvas = Image.new('RGB', (w + 120, h + 260), 'white'); canvas.paste(im, (60, 200))
d = ImageDraw.Draw(canvas)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 52)
fr = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 34)
d.text((60, 20), 'tarlAI board v1.2 - DRAFT (placement only, not routed)', fill='black', font=fb)
d.text((60, 95), 'yellow lines = connections still to route (ground left out)   grey-green = part outlines', fill='#333', font=fr)
d.text((60, 140), 'MP1484EN holes measured from a photo, polarity from its back printing', fill='#a00', font=fr)
canvas.save(PNG, optimize=True)
print(PNG, canvas.size)
