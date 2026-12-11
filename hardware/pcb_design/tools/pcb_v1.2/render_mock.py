"""Picture of the v1.2 MOCK board drawn from Gerbers made from it (top and bottom, like v1.1's preview).
Run from this folder after mock_route.py. Needs kicad-cli, gerbv and Pillow."""
import os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.2', 'mock'))
BOARD = os.path.join(M, 'tarlAI_pcb_v1.2_mock.kicad_pcb')
OUT = os.path.join(M, 'tarlAI_pcb_v1.2_mock_preview.png')
DPI = 800

with tempfile.TemporaryDirectory() as t:
    subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '-o', t + '/', '-l',
                    'F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts', '--subtract-soldermask', '--no-x2',
                    '--no-netlist', '--disable-aperture-macros', BOARD], check=True, capture_output=True)
    subprocess.run(['kicad-cli', 'pcb', 'export', 'drill', '-o', t + '/', '--format', 'excellon',
                    '--excellon-separate-th', '-u', 'mm', BOARD], check=True, capture_output=True)
    g = lambda n: os.path.join(t, 'tarlAI_pcb_v1.2_mock-' + n)
    sides = []
    for side, cu, mask, silk in (('F', 'F_Cu.gtl', 'F_Mask.gts', 'F_Silkscreen.gto'),
                                 ('B', 'B_Cu.gbl', 'B_Mask.gbs', 'B_Silkscreen.gbo')):
        png = os.path.join(t, side + '.png')
        subprocess.run(['gerbv', '-x', 'png', '-D', str(DPI), '-B', '0.03', '-o', png, '-b', '#14532d',
                        '-f', '#111111ff', g('NPTH.drl'), '-f', '#111111ff', g('PTH.drl'),
                        '-f', '#f4f4f0ff', g(silk), '-f', '#d9b45aff', g(mask), '-f', '#1f7a46ff', g(cu),
                        '-f', '#0b3d22ff', g('Edge_Cuts.gm1')], check=True, capture_output=True)
        im = Image.open(png).convert('RGB')
        sides.append(im.transpose(Image.FLIP_LEFT_RIGHT) if side == 'B' else im)

w, h = sides[0].size
pad, head = 60, 250
canvas = Image.new('RGB', (2 * w + 3 * pad, h + head + pad), 'white')
canvas.paste(sides[0], (pad, head)); canvas.paste(sides[1], (2 * pad + w, head))
d = ImageDraw.Draw(canvas)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 64)
fr = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 44)
d.text((pad, 20), 'tarlAI rover board v1.2 MOCK - routed, NOT for ordering', fill='black', font=fb)
d.text((pad, 105), 'MP1484EN holes measured from a photo; IN/OUT end and +/- still to confirm. XT30 cup size unchecked', fill='#a00', font=fr)
d.text((pad, 180), 'TOP (parts side)', fill='#333', font=fr)
d.text((2 * pad + w, 180), 'BOTTOM (seen from below)', fill='#333', font=fr)
canvas.save(OUT, optimize=True)
print(OUT, canvas.size)
