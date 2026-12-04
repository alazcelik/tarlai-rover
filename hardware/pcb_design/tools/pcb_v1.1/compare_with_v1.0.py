"""Prove what v1.1 changed compared with v1.0, from the fab files themselves:
  - silkscreen: changed on purpose (logos, labels, back text), not checked here;
  - copper, solder mask, board outline and drill holes: every difference must lie inside one of the changed
    areas (BOXES): the battery corner and the motor-connector strip (all XT60s -> upright XT30s) and the 2 boxes of
    the battery divider (the sense line from ADS1115 A1, the R1/R2/C3 area at the right edge). Outside them the
    only thing allowed is an edge of the ground pour moving by less than 0.1 mm: the KiCad here (7.0.11) cuts the
    round clearances around pads into slightly different straight segments than the KiCad that made v1.0 when it
    refills the pour. Any real change outside the boxes (a track, pad, via or pour area appearing or
    disappearing) fails the check.
Run from this folder after export.sh. Needs gerbv, numpy, Pillow."""
import os, re, subprocess, sys, tempfile, zipfile
import numpy as np
from scipy import ndimage
from PIL import Image

PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pcb')
ZIPS = {'v1.0': (os.path.join(PCB, 'v1.0', 'fabrication', 'tarlAI_pcb_v1.0_gerbers.zip'), 'tarlAI_v1-'),
        'v1.1': (os.path.join(PCB, 'v1.1', 'fabrication', 'tarlAI_pcb_v1.1_gerbers.zip'), 'tarlAI_v1.1-')}
# changed areas in board mm (from the top-left corner)
BOXES = [(40.5, 80.5, 59.5, 100.1),   # battery corner: old XT60 outline (x 41.6-58.1, y 81.45-100) + margin
         (33.0, 39.0, 57.5, 50.5),     # divider sense line: down from A1 (34.58, 40), along y 48.84
         (56.0, 46.5, 70.1, 61.0),     # divider parts R1, R2, C3 and the BAT+ spur along y 59
         (6.0, 75.5, 41.0, 100.1)]     # motor connectors XT60 -> XT30 (J7, J8) and their track ends
def in_boxes(x, y):
    return any((x >= b[0]) & (x <= b[2]) & (y >= b[1]) & (y <= b[3]) for b in BOXES)
DPI = 600
PX = DPI / 25.4
EDGE_LEFT, EDGE_TOP = -0.05, -0.05     # images start at the outer side of the 0.1 mm outline line
# Fixed picture frame = the board outline (70.1 x 100.1 mm incl. the outline line), so both versions are drawn on
# exactly the same pixel grid. Gerber coordinates: board x 0 = 100 mm, board y 0 = -50 mm (y points up).
W_MM, H_MM = 70.1, 100.1
FRAME = ['-O', f'{(100 + EDGE_LEFT) / 25.4:.6f}x{(-50 - EDGE_TOP - H_MM) / 25.4:.6f}',
         '-W', f'{W_MM / 25.4:.6f}x{H_MM / 25.4:.6f}']
TOL = 2                                # pixels (2 px at 600 dpi = 0.085 mm): allowed edge movement outside the box

bad = []
with tempfile.TemporaryDirectory() as t:
    files = {}
    for v, (z, prefix) in ZIPS.items():
        d = os.path.join(t, v); zipfile.ZipFile(z).extractall(d)
        files[v] = lambda n, d=d, prefix=prefix: os.path.join(d, prefix + n)

    for layer in ('F_Cu.gtl', 'B_Cu.gbl', 'F_Mask.gts', 'B_Mask.gbs', 'Edge_Cuts.gm1'):
        img = {}
        for v in ZIPS:
            png = os.path.join(t, f'{v}_{layer}.png')
            # draw the outline (invisible) in every image so all images share the same frame
            subprocess.run(['gerbv', '-x', 'png', '-D', str(DPI), '-B', '0', '-o', png, '-b', '#000000', *FRAME,
                            '-f', '#ffffffff', files[v](layer), '-f', '#00000000', files[v]('Edge_Cuts.gm1')],
                           check=True, capture_output=True)
            img[v] = np.array(Image.open(png).convert('L')) > 128
        a, b = img['v1.0'], img['v1.1']
        if a.shape != b.shape:
            bad.append(f'{layer}: picture sizes differ {a.shape} {b.shape}'); continue
        ys, xs = np.nonzero(a != b)
        xmm, ymm = xs / PX + EDGE_LEFT, ys / PX + EDGE_TOP
        outside = ~np.logical_or.reduce([(xmm >= b[0]) & (xmm <= b[2]) & (ymm >= b[1]) & (ymm <= b[3]) for b in BOXES])
        # outside the box, a changed pixel is fine only if it sits within TOL pixels of a v1.0 copper edge
        edge = ndimage.binary_dilation(a, iterations=TOL) & ~ndimage.binary_erosion(a, iterations=TOL)
        on_edge = edge[ys, xs]
        n_shift = int((outside & on_edge).sum())
        outside = outside & ~on_edge
        n_out = int(outside.sum())
        if len(xs):
            where = f'changed area x {xmm.min():.1f}-{xmm.max():.1f}, y {ymm.min():.1f}-{ymm.max():.1f} mm'
        else:
            where = 'identical'
        print(f'{layer:15s} {where}; outside the changed areas: {n_shift} edge pixels moved < 0.1 mm, '
              f'{n_out} real changes')
        if n_out:
            bad.append(f'{layer}: {n_out} pixels really changed outside the changed areas, e.g. at '
                       f'({xmm[outside][0]:.2f}, {ymm[outside][0]:.2f}) mm')

    def holes(v, n):
        out = set()
        tool, sizes = None, {}
        for l in open(files[v](n)):
            m = re.match(r'^T(\d+)C([\d.]+)', l)
            if m: sizes[m.group(1)] = float(m.group(2)); continue
            m = re.match(r'^T(\d+)$', l.strip())
            if m: tool = m.group(1); continue
            m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)', l)
            if m: out.add((round(float(m.group(1)) - 100, 3), round(-float(m.group(2)) - 50, 3), sizes.get(tool)))
        return out
    for n in ('PTH.drl', 'NPTH.drl'):
        a, b = holes('v1.0', n), holes('v1.1', n)
        gone, new = a - b, b - a
        inside = lambda h: in_boxes(h[0], h[1])
        stray = [h for h in gone | new if not inside(h)]
        print(f'{n:15s} removed {len(gone)}, added {len(new)} holes; outside the changed areas: {len(stray)}')
        for h in sorted(gone): print(f'    removed  x {h[0]:6.2f} y {h[1]:6.2f}  drill {h[2]} mm')
        for h in sorted(new): print(f'    added    x {h[0]:6.2f} y {h[1]:6.2f}  drill {h[2]} mm')
        if stray:
            bad.append(f'{n}: holes changed outside the changed areas: {stray}')

print('ALL COPPER / MASK / DRILL CHANGES ARE INSIDE THE CHANGED AREAS' if not bad else 'PROBLEM:\n' + '\n'.join(bad))
sys.exit(1 if bad else 0)
