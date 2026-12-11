"""1:1 A4 print of the v1.2 MOCK board for the paper fit test.

Print it at "Actual size" / 100 % (NOT "Fit to page"), then measure the 50 mm bar with a ruler: if it is not exactly
50 mm, the printer scaled the page and the test means nothing. Glue it on cardboard, poke a pin through every hole
centre (the white dots) and push the real parts in.

Drawn from Gerbers of the mock board: pad rings and holes (black ring, white centre), silkscreen labels and part
outlines (black), part bodies from the fab layer (grey), board edge. Run from this folder after mock_route.py.
Needs kicad-cli, gerbv and Pillow.
"""
import os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.normpath(os.path.join(HERE, '..', '..', 'pcb', 'v1.2', 'mock'))
BOARD = os.path.join(M, 'tarlAI_pcb_v1.2_mock.kicad_pcb')
OUT = os.path.join(M, 'tarlAI_pcb_v1.2_paper_test_A4.pdf')
DPI = 600
PX = DPI / 25.4                                  # pixels per mm
BOARD_W, BOARD_H = 70.0, 100.0                   # mm, outer board edge
A4_W, A4_H = 210.0, 297.0
LEFT, TOP = 20.0, 30.0                           # where the board's top-left corner goes on the page (mm)

with tempfile.TemporaryDirectory() as t:
    subprocess.run(['kicad-cli', 'pcb', 'export', 'gerbers', '-o', t + '/', '-l', 'F.SilkS,F.Mask,F.Fab,Edge.Cuts', '--exclude-value', '--exclude-refdes',
                    '--no-x2', '--no-netlist', '--disable-aperture-macros', BOARD], check=True, capture_output=True)
    subprocess.run(['kicad-cli', 'pcb', 'export', 'drill', '-o', t + '/', '--format', 'excellon', '-u', 'mm', BOARD],
                   check=True, capture_output=True)
    g = lambda n: os.path.join(t, 'tarlAI_pcb_v1.2_mock-' + n)
    drills = [os.path.join(t, f) for f in os.listdir(t) if f.endswith('.drl')]
    png = os.path.join(t, 'top.png')
    cmd = ['gerbv', '-x', 'png', '-D', str(DPI), '-B', '0', '-o', png, '-b', '#ffffff']
    for d in drills:
        cmd += ['-f', '#ffffffff', d]                # first file is drawn on top: white hole centres
    cmd += ['-f', '#000000ff', g('F_Silkscreen.gto'), '-f', '#000000ff', g('F_Mask.gts'),
            '-f', '#b8b8b8ff', g('F_Fab.gbr'), '-f', '#000000ff', g('Edge_Cuts.gm1')]
    subprocess.run(cmd, check=True, capture_output=True)
    board = Image.open(png).convert('RGB')

# gerbv crops to the drawn extent, which is the board edge plus half the edge line width on each side
bbox = ImageOps.invert(board).getbbox()
board = board.crop(bbox)
board = board.resize((round(BOARD_W * PX), round(BOARD_H * PX)), Image.LANCZOS)

page = Image.new('RGB', (round(A4_W * PX), round(A4_H * PX)), 'white')
page.paste(board, (round(LEFT * PX), round(TOP * PX)))
d = ImageDraw.Draw(page)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', round(4.2 * PX))
fr = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', round(3.0 * PX))
fs = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', round(2.4 * PX))
mm = lambda v: round(v * PX)

d.text((mm(LEFT), mm(10)), 'tarlAI rover board v1.2 - PAPER FIT TEST (1:1, top side)', fill='black', font=fb)
d.text((mm(LEFT), mm(17)), 'Print at "Actual size" / 100 %, never "Fit to page". Then check the 50 mm bar.',
       fill='#a00000', font=fr)

# 50 mm scale bar with 10 mm ticks, below the board
y0 = TOP + BOARD_H + 12
d.rectangle((mm(LEFT), mm(y0), mm(LEFT + 50), mm(y0 + 1.0)), fill='black')
for i in range(6):
    x = LEFT + 10 * i
    d.rectangle((mm(x) - 2, mm(y0 - 3), mm(x) + 2, mm(y0 + 1)), fill='black')
    d.text((mm(x - 1), mm(y0 + 2)), str(10 * i), fill='black', font=fs)
d.text((mm(LEFT + 53), mm(y0 - 1.5)), '<- must measure exactly 50 mm', fill='black', font=fr)

notes = ['How to use it:',
         '1. Measure the bar. Not 50 mm? Fix the print settings and print again.',
         '2. Glue the sheet on cardboard / foam board.',
         '3. Poke a pin through the white dot in the middle of every hole.',
         '4. Push in the real parts and check they line up, especially:',
         '    - the TB6612 (two 1x8 rows, 16.2 mm apart)',
         '    - both MP1484EN modules (2 holes per terminal, "100" coil on the right, minus marks at the top)',
         '    - the XT30s, the Pi 2x20 header, the 470 uF caps',
         '5. Lay the Pi, TB6612 and ADS1115 on top and look for parts that hit each other.',
         '',
         'Grey = part bodies (fab layer). This is the MOCK: do not order from this sheet.']
for i, s in enumerate(notes):
    d.text((mm(LEFT), mm(y0 + 9 + 5.2 * i)), s, fill='black', font=fr if i else fb)

page.save(OUT, resolution=DPI)
print(OUT)
