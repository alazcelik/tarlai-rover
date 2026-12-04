"""Picture of PCB v1.1 drawn from the Gerber files themselves (what the fab will make), top and bottom.
Run from this folder after export.sh. Needs gerbv and Pillow."""
import os, subprocess, tempfile, zipfile
from PIL import Image, ImageDraw, ImageFont

V = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pcb', 'v1.1')
OUT = os.path.join(V, 'images', 'tarlAI_pcb_v1.1_preview.png')
DPI = 800

with tempfile.TemporaryDirectory() as t:
    zipfile.ZipFile(os.path.join(V, 'fabrication', 'tarlAI_pcb_v1.1_gerbers.zip')).extractall(t)
    g = lambda n: os.path.join(t, 'tarlAI_v1.1-' + n)
    sides = []
    for side, cu, mask, silk in (('F', 'F_Cu.gtl', 'F_Mask.gts', 'F_Silkscreen.gto'), ('B', 'B_Cu.gbl', 'B_Mask.gbs', 'B_Silkscreen.gbo')):
        png = os.path.join(t, side + '.png')
        # gerbv draws the LAST file at the bottom: holes on top, then silkscreen, gold pads (mask openings), copper
        subprocess.run(['gerbv', '-x', 'png', '-D', str(DPI), '-B', '0.03', '-o', png, '-b', '#14532d',
                        '-f', '#111111ff', g('NPTH.drl'), '-f', '#111111ff', g('PTH.drl'),
                        '-f', '#f4f4f0ff', g(silk), '-f', '#d9b45aff', g(mask), '-f', '#1f7a46ff', g(cu),
                        '-f', '#0b3d22ff', g('Edge_Cuts.gm1')], check=True, capture_output=True)
        im = Image.open(png).convert('RGB')
        if side == 'B':
            im = im.transpose(Image.FLIP_LEFT_RIGHT)   # seen from below
        sides.append(im)

w, h = sides[0].size
pad, head = 60, 170
canvas = Image.new('RGB', (2 * w + 3 * pad, h + head + pad), 'white')
canvas.paste(sides[0], (pad, head)); canvas.paste(sides[1], (2 * pad + w, head))
d = ImageDraw.Draw(canvas)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 64)
fr = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 44)
d.text((pad, 20), 'tarlAI rover board v1.1 - 70 x 100 mm, drawn from the Gerber files', fill='black', font=fb)
d.text((pad, 105), 'TOP (parts side)', fill='#333', font=fr)
d.text((2 * pad + w, 105), 'BOTTOM (seen from below)', fill='#333', font=fr)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
canvas.save(OUT, optimize=True)
print(OUT, canvas.size)
