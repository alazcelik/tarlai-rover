"""Connectivity straight from the manufactured files, not from KiCad's own netlist:
the copper Gerbers (F.Cu, B.Cu) are rasterised, joined through every plated hole in the drill file, and the
resulting copper islands are compared with the robot's wiring (EXPECT in verify_pcb.py).
Also checks: drill hits in the drill files = pads + vias on the board.
v1.2 mock: makes its own Gerbers from the mock board (kicad-cli) into a temporary folder.
Run from this folder after mock_route.py. Needs gerbv, KiCad 7 (pcbnew), numpy, scipy, Pillow."""
import os, re, subprocess, tempfile, zipfile
import numpy as np, pcbnew
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.join(HERE, '..', '..', 'pcb', 'v1.2')
BOARD = os.path.join(V, 'mock', 'tarlAI_pcb_v1.2_mock.kicad_pcb')
DPI = 1016
PX = DPI / 25.4                    # pixels per mm

# names of the pads (what each pin IS) and the expected nets: reuse verify_pcb.py so both checks agree
vsrc = open(os.path.join(HERE, 'verify_pcb.py')).read()
ns = {}
exec(vsrc[vsrc.index('TB=['):vsrc.index('pads={}')], ns)                 # fn(ref, pad) -> pad name
exec(vsrc[vsrc.index('PIGND='):vsrc.index('# motor terminals')], ns)    # EXPECT list of sets
EXPECT = [frozenset(e) for e in ns['EXPECT']] + [
    frozenset({'TB6612 AO1', 'Motor-left XT30 pad1'}), frozenset({'TB6612 AO2', 'Motor-left XT30 pad2'}),
    frozenset({'TB6612 BO1', 'Motor-right XT30 pad2'}), frozenset({'TB6612 BO2', 'Motor-right XT30 pad1'})]

board = pcbnew.LoadBoard(BOARD)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = bb.GetX() / 1e6, bb.GetY() / 1e6          # KiCad coordinates of the image's top-left corner
pads, n_pads = {}, 0
for f in board.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            n_pads += 1
        name = ns['fn'](f.GetReference(), p.GetNumber()) if p.GetNumber() else None
        if name:
            pos = p.GetPosition()
            pads[name] = (pos.x / 1e6, pos.y / 1e6)
n_vias = sum(1 for t in board.GetTracks() if t.GetClass() == 'PCB_VIA')
n_npth = sum(1 for f in board.GetFootprints() for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)

with tempfile.TemporaryDirectory() as t:
    subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '-o', t + '/', '-l', 'F.Cu,B.Cu,Edge.Cuts', '--no-x2',
                    '--no-netlist', '--disable-aperture-macros', BOARD], check=True, capture_output=True)
    subprocess.run(['kicad-cli', 'pcb', 'export', 'drill', '-o', t + '/', '--format', 'excellon',
                    '--excellon-separate-th', '-u', 'mm', BOARD], check=True, capture_output=True)
    g = lambda n: os.path.join(t, 'tarlAI_pcb_v1.2_mock-' + n)
    lay = {}
    for n, f in (('F', 'F_Cu.gtl'), ('B', 'B_Cu.gbl')):
        png = os.path.join(t, n + '.png')
        # the outline is drawn invisibly (alpha 0) only so both layers get exactly the same image frame
        subprocess.run(['gerbv', '-x', 'png', '-D', str(DPI), '-B', '0', '-o', png, '-b', '#000000',
                        '-f', '#ffffffff', g(f), '-f', '#00000000', g('Edge_Cuts.gm1')], check=True, capture_output=True)
        a = np.array(Image.open(png).convert('L')) > 128
        lay[n] = ndimage.label(a)[0]
    holes = []
    for name in ('PTH.drl', 'NPTH.drl'):
        for l in open(g(name)):
            m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)', l)
            if m:
                holes.append((name, float(m.group(1)), -float(m.group(2))))   # Excellon y is upward

# Gerber image frame: gerbv crops to the drawn extent, which is the board outline (0.1 mm line, centred on the edge)
def pix(x, y):
    return int(round((x - X0) * PX)), int(round((y - Y0) * PX))

parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def island(layer, x, y):
    px, py = pix(x, y)
    lab = lay[layer]
    for dx, dy in ((0, 0), (8, 0), (-8, 0), (0, 8), (0, -8), (12, 12), (-12, -12)):   # ring around the hole centre
        v = lab[py + dy, px + dx]
        if v:
            return (layer, int(v))
    return None

no_copper = 0
for kind, x, y in holes:
    if kind != 'PTH.drl':
        continue
    a, b = island('F', x, y), island('B', x, y)
    if a is None or b is None:
        no_copper += 1
        continue
    parent[find(a)] = find(b)          # a plated hole joins the top and bottom copper

groups = {}
for name, (x, y) in pads.items():
    c = island('F', x, y) or island('B', x, y)
    groups.setdefault(find(c) if c else ('none', name), set()).add(name)
got = {frozenset(s) for s in groups.values()}

n_pth_holes = sum(1 for h in holes if h[0] == 'PTH.drl')
n_npth_holes = sum(1 for h in holes if h[0] == 'NPTH.drl')
problems = []
for e in EXPECT:
    if e not in got:
        problems.append(f'expected {sorted(e)}, copper has {[sorted(s) for s in got if s & e]}')
for s in got:
    if len(s) > 1 and s not in EXPECT:
        problems.append(f'unexpected copper connection {sorted(s)}')
if no_copper:
    problems.append(f'{no_copper} plated holes without copper on both sides')
if n_pth_holes != n_pads + n_vias:
    problems.append(f'plated drill hits {n_pth_holes} != pads {n_pads} + vias {n_vias}')
if n_npth_holes != n_npth:
    problems.append(f'unplated drill hits {n_npth_holes} != unplated pads {n_npth}')

print(f'plated drill hits: {n_pth_holes} = {n_pads} plated pads + {n_vias} vias'
      f'  {"OK" if n_pth_holes == n_pads + n_vias else "MISMATCH"}')
print(f'unplated drill hits: {n_npth_holes} = {n_npth} mounting holes  {"OK" if n_npth_holes == n_npth else "MISMATCH"}')
print(f'nets expected: {len(EXPECT)} | found in the copper: {sum(e in got for e in EXPECT)}')
print('PROBLEMS:\n' + '\n'.join(problems) if problems else 'GERBER CONNECTIVITY MATCHES THE WIRING EXACTLY')
