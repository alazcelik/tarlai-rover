"""PCB v1.1, step 3: logos on the top silkscreen.

Why this script exists instead of re-running the whole v1.0 build: the copper of v1.0 was routed and checked
four ways. connectors_xt30.py and battery_divider.py make v1.1 from it (small, checked copper changes); this
script then adds silkscreen
only, so it cannot touch copper, drills or solder mask.

What it does:
  1. removes the old "tarlAI / rover board v1" text (left middle of the top side),
  2. turns each logo picture into one-colour shapes (silkscreen is white ink only, no colours),
  3. places each logo in a free spot that stays visible with every module plugged in,
  4. refuses to save if a logo would touch a pad, a part outline (courtyard) or other silkscreen text.

Run from this folder, right after battery_divider.py:  python3 add_logos.py
Needs: KiCad 7 (pcbnew Python module), potrace, rsvg-convert, numpy, opencv-python, Pillow, shapely.
"""
import json, os, subprocess, tempfile
import numpy as np, cv2, pcbnew
from PIL import Image
from shapely.geometry import Polygon, LineString, MultiPolygon, GeometryCollection
from shapely.ops import split

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb'))
SRC_BOARD = OUT_BOARD = os.path.join(PCB, 'v1.1', 'kicad', 'tarlAI_pcb_v1.1.kicad_pcb')   # made by connectors_xt30.py + battery_divider.py
OUT_DIR = os.path.join(PCB, 'v1.1', 'kicad')
LOGOS = os.path.join(PCB, 'v1.1', 'logos')

OX, OY = 100.0, 50.0   # the board's top-left corner sits at (100, 50) mm in KiCad coordinates
PX = 0.02              # tracing resolution: 0.02 mm per pixel (much finer than the 0.15 mm the fab can print)
MIN_FEATURE = 0.10     # specks and hairline gaps smaller than this are cleaned up before tracing
CLEARANCE = 0.30       # minimum distance from a logo to pads, part outlines and other silkscreen


# ---------- 1. pictures -> black/white masks (True = white silkscreen ink) ----------
def mask_anku():
    """ANKU logo: blue becomes bare board (green), gold and white become silkscreen.
    The white page around the round logo must not turn into a white square, so it is flood-filled away."""
    a = np.array(Image.open(os.path.join(LOGOS, 'anku_source.png')).convert('RGB')).astype(int)
    lum = 0.30 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]
    # Soft (grey) mask instead of black/white: the source is only 471 px wide, and keeping its smooth edges while
    # it is enlarged, then cutting to black/white at the final size, gives much cleaner letters and lattice lines.
    silk = np.clip((lum - 80) / 80, 0, 1).astype(np.float32)       # 0 = blue (bare board), 1 = gold/white (ink)
    page = ((lum > 235) * 255).astype(np.uint8)
    h, w = page.shape
    fill_mask = np.zeros((h + 2, w + 2), np.uint8)
    for x, y in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if page[y, x] == 255:
            cv2.floodFill(page, fill_mask, (x, y), 128)
    silk[page == 128] = 0
    return silk


def mask_bilsem():
    """Yasemin Karakaya BILSEM logo: black background becomes bare board, every coloured part becomes silkscreen."""
    a = np.array(Image.open(os.path.join(LOGOS, 'bilsem_source.png')).convert('RGB')).astype(int)
    # soft (grey) mask, cut to black/white only at the final size: sharper edges than thresholding the small source
    return np.clip((a.max(axis=2) - 60) / 60, 0, 1).astype(np.float32)


def mask_svg(name, width_px):
    """The tarlAI files are already one-colour SVGs (black = ink). Render them big, then threshold."""
    with tempfile.TemporaryDirectory() as t:
        png = os.path.join(t, 'r.png')
        subprocess.run(['rsvg-convert', '-w', str(width_px), '-b', 'white', os.path.join(LOGOS, name), '-o', png], check=True)
        m = np.array(Image.open(png).convert('L')) < 128
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]   # crop to the ink


def mask_tarlai():
    """Leaf mark on top, 'tarlAI' wordmark underneath, same width, small gap."""
    mark = mask_svg('tarlai_mark_silk.svg', 1600)
    word = mask_svg('tarlai_wordmark_silk.svg', 2400)
    W = 2000
    word = cv2.resize(word.astype(np.uint8) * 255, (W, int(word.shape[0] * W / word.shape[1])), interpolation=cv2.INTER_AREA) > 127
    mw = int(W * 0.78)   # the leaf is a little narrower than the word, so it does not look too heavy
    mark = cv2.resize(mark.astype(np.uint8) * 255, (mw, int(mark.shape[0] * mw / mark.shape[1])), interpolation=cv2.INTER_AREA) > 127
    gap = int(W * 0.07)
    out = np.zeros((mark.shape[0] + gap + word.shape[0], W), bool)
    x0 = (W - mw) // 2
    out[:mark.shape[0], x0:x0 + mw] = mark
    out[mark.shape[0] + gap:, :] = word
    return out


def mask_raspberry():
    """Raspberry Pi logo (picture from the owner): its black outline becomes white silkscreen.
    Marks where the Pi plugs in; hidden once the Pi is in its socket."""
    a = np.array(Image.open(os.path.join(LOGOS, 'rpi_source.png')).convert('L'))
    m = a < 128
    ys, xs = np.where(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]   # crop to the ink


# ---------- 2. where each logo goes (board mm from the top-left corner, parts side up) ----------
# These are the only top-side spots that stay visible with the Pi, TB6612, ADS1115 and regulators plugged in.
SPOTS = [
    # name,   mask,         free box x0, y0, x1, y1      (optional: keep-outs this logo may overlap)
    # left middle: under the TB6612, left of the servo labels, above MOTOR LEFT
    ('tarlAI', mask_tarlai, (1.3, 61.4, 18.9, 79.3)),
    # bottom right, in the space the battery XT60 left: YK (BILSEM) and ANKU side by side, between the regulators
    # (above), the BATTERY 2S label and battery XT30 (below), the right-motor XT30 (left) and the corner screw hole
    ('BILSEM', mask_bilsem, (41.0, 80.15, 55.5, 91.6)),
    ('ANKU',   mask_anku,   (56.4, 80.15, 69.45, 92.7)),
    # inside the Pi outline (so J1's outline is allowed here), between the PLUGS IN FACE DOWN text and the 2x20 socket
    ('PI',     mask_raspberry, (28.0, 13.9, 42.0, 23.2), {'J1 outline'}),
]


def fit(mask, box):
    """Scale the mask to fill the box (keeping its shape) at PX mm/pixel. Returns mask and its top-left in mm."""
    x0, y0, x1, y1 = box
    h, w = mask.shape
    s = min((x1 - x0) / w, (y1 - y0) / h)            # mm per source pixel
    W, H = int(round(w * s / PX)), int(round(h * s / PX))
    # resize the soft (grey) version, then threshold: gives smooth edges instead of staircase pixels
    m = cv2.resize(mask.astype(np.float32), (W, H), interpolation=cv2.INTER_LANCZOS4) > 0.5
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(MIN_FEATURE / PX),) * 2)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, k)    # drop specks
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k).astype(bool)        # close hairline gaps
    left = x0 + ((x1 - x0) - W * PX) / 2
    top = y0 + ((y1 - y0) - H * PX) / 2
    return m, left, top


def trace(mask):
    """Bitmap -> smooth outlines with potrace. Returns a list of polygons, each [outline, hole, hole, ...] in pixels
    (y measured downward like the image)."""
    with tempfile.TemporaryDirectory() as t:
        pbm = os.path.join(t, 'm.pbm')
        Image.fromarray(~mask).convert('1').save(pbm)     # PBM: black = ink
        out = subprocess.run(['potrace', '-b', 'geojson', '-t', '4', '-a', '1.0', '-O', '0.1', '-o', '-', pbm],
                             check=True, capture_output=True, text=True).stdout
    H = mask.shape[0]
    polys = []
    for f in json.loads(out)['features']:
        rings = f['geometry']['coordinates']
        polys.append([[(x, H - y) for x, y in ring] for ring in rings])   # potrace puts y=0 at the bottom
    return polys


def without_holes(shape):
    """Cut a shape with holes (letter counters, the lattice) into pieces that have no holes.
    Why: KiCad 7 can only store a hole by cutting a thin slit from the hole to the outline, and with hundreds of
    holes those slits overlap and the fill breaks into stripes (seen in the first render, and a fab's CAM software
    could read it the same way). Pieces without holes that touch edge to edge print as one solid shape."""
    todo, done = [shape], []
    while todo:
        g = todo.pop()
        if isinstance(g, (MultiPolygon, GeometryCollection)):
            todo.extend(p for p in g.geoms if isinstance(p, (Polygon, MultiPolygon)))
            continue
        if g.is_empty:
            continue
        if not g.interiors:
            done.append(g)
            continue
        # a vertical cut through the middle of the first hole splits that hole open
        hx = g.interiors[0].centroid.x
        _, miny, _, maxy = g.bounds
        parts = split(g, LineString([(hx, miny - 1), (hx, maxy + 1)]))
        if len(parts.geoms) < 2:                              # cut missed (odd hole shape): use a point on its edge
            hx = g.interiors[0].coords[0][0] + 1e-3
            parts = split(g, LineString([(hx, miny - 1), (hx, maxy + 1)]))
        todo.extend(parts.geoms)
    return done


# ---------- 3. edit the board ----------
mm = pcbnew.FromMM
board = pcbnew.LoadBoard(SRC_BOARD)

def keepouts():
    """Everything a logo must not touch, as rectangles in board mm."""
    r = []
    def add(bb, what):
        r.append((bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY, bb.GetRight() / 1e6 - OX, bb.GetBottom() / 1e6 - OY, what))
    for f in board.GetFootprints():
        crt = f.GetCourtyard(pcbnew.F_CrtYd)
        if crt.OutlineCount():
            add(crt.BBox(), f.GetReference() + ' outline')
        for p in f.Pads():
            add(p.GetBoundingBox(), f'{f.GetReference()} pad {p.GetNumber()}')
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS:
                add(g.GetBoundingBox(), f.GetReference() + ' silkscreen')
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            add(d.GetBoundingBox(), 'text "%s"' % d.GetText() if d.GetClass() == 'PCB_TEXT' else 'board silkscreen')
    return r


OLD_TEXT = ('tarlAI', 'rover board v1')     # the old top-side name, replaced by the logos
# (the old text is removed at the very end: in KiCad 7's Python, Board.Remove() breaks later SWIG calls)
KEEP = [k for k in keepouts() if k[4] not in ['text "%s"' % t for t in OLD_TEXT]]
if not any(d.GetClass() == 'PCB_TEXT' and d.GetText() in OLD_TEXT for d in board.GetDrawings()):
    raise SystemExit('logos are already on this board: run connectors_xt30.py first (it starts again from v1.0)')
EDGE = board.GetBoardEdgesBoundingBox()
BW, BH = EDGE.GetWidth() / 1e6 - 0.1, EDGE.GetHeight() / 1e6 - 0.1
report = []
for name, make, box, *allowed in SPOTS:
    allowed = allowed[0] if allowed else set()
    m, left, top = fit(make(), box)
    x0, y0 = left, top
    x1, y1 = left + m.shape[1] * PX, top + m.shape[0] * PX
    # safety: the logo rectangle (plus clearance) must not touch anything else, and must stay 0.5 mm inside the edge
    hits = [w for (a, b, c, d, w) in KEEP if w not in allowed and a < x1 + CLEARANCE and c > x0 - CLEARANCE and b < y1 + CLEARANCE and d > y0 - CLEARANCE]
    if hits or x0 < 0.5 or y0 < 0.5 or x1 > BW - 0.5 or y1 > BH - 0.5:
        raise SystemExit(f'{name} logo at ({x0:.2f},{y0:.2f})-({x1:.2f},{y1:.2f}) collides with: {hits or "board edge"}')
    n_pts = n_pieces = 0
    for rings in trace(m):
        shape = Polygon(rings[0], rings[1:]).buffer(0)          # buffer(0) repairs any tiny self-touching
        for piece in without_holes(shape):
            pts = list(piece.exterior.coords)[:-1]           # last point repeats the first one
            if len(pts) < 3 or piece.area * PX * PX < 1e-4:
                continue
            outline = pcbnew.SHAPE_LINE_CHAIN()
            for px, py in pts:
                outline.Append(mm(OX + left + px * PX), mm(OY + top + py * PX))
            outline.SetClosed(True)
            one = pcbnew.SHAPE_POLY_SET()
            one.AddOutline(outline)
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_POLY)
            s.SetLayer(pcbnew.F_SilkS)
            s.SetFilled(True)
            s.SetWidth(0)
            s.SetPolyShape(one)
            board.Add(s)
            n_pts += len(pts); n_pieces += 1
    report.append(f'{name:7s} {x1 - x0:5.1f} x {y1 - y0:4.1f} mm at x {x0:5.1f}-{x1:5.1f}, y {y0:5.1f}-{y1:5.1f}  ({n_pieces} pieces, {n_pts} points)')

# ---------- 4. back side (bottom silkscreen, mirrored so it reads correctly from below) ----------
def back_text(text, x, y, size, bold_mm):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text); t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(bold_mm))
    t.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
    return t
def check_back(t, what):
    """Back text must keep clear of every pad and hole (they go through the board) and stay inside the board."""
    bb = t.GetBoundingBox()
    x0, y0, x1, y1 = bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY, bb.GetRight() / 1e6 - OX, bb.GetBottom() / 1e6 - OY
    hits = [w for (a, b, c, d, w) in BACK_PADS if a < x1 + CLEARANCE and c > x0 - CLEARANCE
            and b < y1 + CLEARANCE and d > y0 - CLEARANCE]
    if hits or x0 < 0.5 or y0 < 0.5 or x1 > BW - 0.5 or y1 > BH - 0.5:
        raise SystemExit(f'{what} at ({x0:.2f},{y0:.2f})-({x1:.2f},{y1:.2f}) collides with: {hits or "board edge"}')
    report.append(f'{what:7s} {x1 - x0:5.1f} x {y1 - y0:4.1f} mm at x {x0:5.1f}-{x1:5.1f}, y {y0:5.1f}-{y1:5.1f} (back)')

# pads and holes that reach the back side (through-hole pads, mounting holes)
BACK_PADS = []
for f in board.GetFootprints():
    for p in f.Pads():
        if p.IsOnLayer(pcbnew.B_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            bb = p.GetBoundingBox()
            BACK_PADS.append((bb.GetLeft() / 1e6 - OX, bb.GetTop() / 1e6 - OY, bb.GetRight() / 1e6 - OX,
                              bb.GetBottom() / 1e6 - OY, f'{f.GetReference()} pad {p.GetNumber()}'))

# the owner's name, big, in the empty space on the back behind the Pi (Turkish letters: KiCad's font has them)
NAME = 'Alaz İhsan ÇELİK'
name = back_text(NAME, 35.0, 12.5, 4.0, 0.6)
check_back(name, 'NAME')
board.Add(name)
for d in board.GetDrawings():
    if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.B_SilkS and 'rover board v1' in d.GetText():
        # board name at the bottom of the back, just above the 3 XT30 pin rows (y 95-99 is their pins)
        d.SetText('tarlAI rover board v1.1')
        d.SetPosition(pcbnew.VECTOR2I(mm(OX + 35.0), mm(OY + 92.6)))
        check_back(d, 'BOTTOM')

for d in list(board.GetDrawings()):
    if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.F_SilkS and d.GetText() in OLD_TEXT:
        board.Remove(d)                                      # its spot is now the tarlAI logo

os.makedirs(OUT_DIR, exist_ok=True)
board.SetFileName(OUT_BOARD)
pcbnew.SaveBoard(OUT_BOARD, board)
print('\n'.join(report))
print('saved', os.path.relpath(OUT_BOARD, HERE))
