import sys,csv,json,pickle,math
from design import *; import gen
OUT=sys.argv[1]
C,PI,r=pickle.load(open(OUT+'/board.pkl','rb')); ver=json.load(open(OUT+'/verify.json'))
net=list(csv.DictReader(open(OUT+'/tarlAI_motherboard_netlist.csv')))
pl=list(csv.DictReader(open(OUT+'/tarlAI_motherboard_placement.csv')))
jp=list(csv.DictReader(open(OUT+'/tarlAI_motherboard_jumpers.csv')))
L=[]; w=L.append
w('# TarlAI Rover Motherboard v1.1 — 3D-printed carrier board (ribbon-cable Pi)\n')
w('Single-sided printed carrier plate (85 × 65 × 3 mm) that connects any 40-pin Raspberry Pi (Zero 2 W, 3, 4 or 5) by a 40-pin IDC ribbon cable to a DRV8833 motor driver, an ADS1115 ADC, two MG90S pan/tilt servos, a capacitive soil sensor and two isolated power rails. Wires are 22–24 AWG solid core pressed into 1.5 × 1.5 mm channels on the underside. It bolts onto the floor of the tarlAI chassis (the +20 mm wide / +15 mm tall version).\n')
w('## Files\n')
for f,d in [('tarlAI_motherboard.stl','Printable board (standoffs included).'),
            ('tarlAI_motherboard.scad','OpenSCAD source that rebuilds the same plate: hole list, channel list, jumper list, labels. Edit and re-render. Use OpenSCAD 2024+ with the Manifold backend (Preferences → Advanced); the old CGAL engine takes many minutes on the ~300 channel slots.'),
            ('tarlAI_base_motherboard.stl','Chassis base with the 4 M3 holes for the board. Replaces tarlAI_base.stl; nothing else on it changed.'),
            ('tarlAI_pi_deck.stl','Pi deck: universal mounting plate above the motherboard (Pi 3/4/5 and Pi Zero hole patterns).'),
            ('tarlAI_pi_deck_spacer_x4.stl','22 mm spacer tube; print 4.'),
            ('tarlAI_motherboard_netlist.csv','Pin-to-pin connection table (every pin, its net, function and X/Y).'),
            ('tarlAI_motherboard_placement.csv','Component placement: pin-1 X/Y, row direction, body outline, every pin coordinate.'),
            ('tarlAI_motherboard_jumpers.csv','Top-side jumper bridges (hole A → hole B).'),
            ('tarlAI_wiring_bottom.png','Wiring map of the channel side, drawn as you see it with the board flipped over.'),
            ('tarlAI_wiring_top.png','Component side with the top jumpers.'),
            ('tarlAI_motherboard_preview.png','Relief render of both faces.'),
            ('tarlAI_motherboard_in_chassis.png','Board and component envelopes in the chassis.')]:
    w(f'- `{f}` — {d}')
w('\n## Fit in the chassis\n')
w('- The board lies flat on the base floor between the wall lugs, centred: board X runs front→rear (X = 0 is the cockpit end, engraved **FRONT**), board Y runs left→right.')
w('- Four 6 mm standoffs are printed on the underside. The Pi deck sits on four 22 mm spacers on the same holes, so one **M3 × 40 bolt** per corner goes up through base, board standoff, board, spacer and deck, with the nut on top of the deck. (Without the deck, M3 × 16 is enough.) The matching holes are in `tarlAI_base_motherboard.stl` at chassis (x, z) = (13.5, ±38.5) and (70.5, ±38.5); each standoff seats on solid plate, 3.0 mm from the nearest existing slot.')
w('- Checked against base, both walls, cockpit, rear door and roof: zero overlap for the board and for height envelopes of every module (DRV8833 16 mm, ADS1115 14 mm, terminal blocks 11 mm, servo/soil plugs 12 mm, J1 with ribbon plug 18 mm), the deck, the spacers, a Pi 4 envelope (the tallest supported Pi, USB/Ethernet 17.5 mm) and the ribbon fold. The Pi 4 envelope tops out at y = 73.2 mm; the roof underside is at 77.5 mm.')
w('- Board top sits 25.7 mm above the ground plane of the chassis model (base top 16.7 mm + 6 mm standoff + 3 mm board).\n')
w('## Printing\n')
w('- Print **top face down** on the bed: channels, jumper landing holes and standoffs then face up and need no supports.')
w('- PETG or ASA rather than PLA, so tack soldering does not soften the plate. 0.2 mm layers, 4 walls, 40 % infill or more.')
w('- Holes are nominal: 1.0 mm for header pins, 1.3 mm for the 5.08 mm screw-terminal pins (their pins are thicker than 1.0 mm), 1.0 mm for jumper holes, 3.2 mm for M3. Printers usually shrink small holes, so run a 1.0 mm drill through if a pin will not seat.\n')
w('## Verification (computed on the real channel geometry)\n')
w(f"- Shorts between nets (bottom channels, top jumpers, holes): **{len(ver['shorts'])}**")
w(f"- Every net fully connected: **{'yes' if ver['all_nets_connected'] else 'NO'}**; 5.1 V, 5.8 V, 3.3 V and GND never share a channel or hole.")
w(f"- 5.8 V actuator rail to the nearest 5.1 V / 3.3 V / I²C / analog channel or pin: **{ver['min_clearance_5V8_to_logic_mm']} mm** edge to edge (spec ≥ 4.0 mm).")
w(f"- Thinnest printed wall between two different channels: {ver['min_wall_channel_channel_mm']} mm; between a channel and another net's hole: {ver['min_wall_channel_foreign_hole_mm']} mm.")
w('- All component holes are on the 2.54 mm grid: x = %.2f + 2.54·i, y = %.2f + 2.54·j.\n'%(GX0,GY0))
w('## Netlist\n')
w('| Net | Class | Pins |'); w('|---|---|---|')
from collections import OrderedDict
g=OrderedDict()
for row in net: g.setdefault(row['net'],[]).append(row)
for n,rows in g.items():
    w(f"| {n} | {rows[0]['class']} | "+', '.join(f"{x['pin (ref.pin)']} ({x['function']})" for x in rows)+' |')
w('\nJ1 numbering is standard top-down Raspberry Pi numbering (pin 1 = 3.3 V, pin 2 = 5 V). The board carries an engraved ring next to pin 1 of every part. U2 ADDR is tied to GND, which sets I²C address 0x48.\n')
w('## Top-side jumper bridges\n')
from collections import Counter
holes_=Counter([(j['hole A X'],j['hole A Y']) for j in jp]+[(j['hole B X'],j['hole B Y']) for j in jp])
shared_=[h for h,c in holes_.items() if c>1]
note_=(' (where two jumpers end at the same hole, both wires go through it)' if shared_ else '')
w(('Every other connection is routed in one layer. A fully planar route is impossible with this netlist: J1 puts GND pins between AIN1/AIN2 and PAN, and the two 3.3 V pins (1 and 17) sit on either side of the BIN pins, so at least about 5 crossings are forced. The placement and routing search got it down to the %d below%s. Each jumper is a short piece of wire on the top face in a 0.8 mm groove, going down through the two holes into the bottom channels. No jumper runs under a terminal block, header or the J1 box header, so every part still sits flat. No jumper of the 5.8 V rail comes within 4 mm of a logic line.\n')%(len(jp),note_))
w('| Jumper | Net | Hole A (X, Y) | Hole B (X, Y) | Length |'); w('|---|---|---|---|---|')
for j in jp: w(f"| {j['jumper']} | {j['net']} | {j['hole A X']}, {j['hole A Y']} | {j['hole B X']}, {j['hole B Y']} | {j['length mm']} mm |")
w('\n## Component placement (mm, origin = bottom-left corner of the top face)\n')
w('| Ref | Part | Pin 1 (X, Y) | Row direction |'); w('|---|---|---|---|')
for p in pl: w(f"| {p['ref']} | {p['part']} | {p['pin 1 X mm']}, {p['pin 1 Y mm']} | {p['row direction']} |")
w('\nTerminal blocks TB1–TB4 all sit on the board edge. The motor driver, servos, 5.8 V input and motor outputs are grouped at the front; the ADS1115, soil sensor and 5.1 V input are at the rear, away from the motor and servo headers.\n')
w('## Pin orders I assumed — check against your modules\n')
w('- **U1 DRV8833**: header A (pins 1→6) = VM, GND, AIN1, AIN2, BIN1, BIN2. Header B (pins 1→6) = AOUT1, AOUT2, BOUT1, BOUT2, EEP (nSLEEP), ULT/FAULT (not connected). Header B is 12.7 mm from header A, to the left when looking from A pin 1 toward A pin 6. Breakout boards differ, so compare with yours before soldering. If yours differs, change the names in `place.py` and re-route.')
w('- **U2 ADS1115**: VDD, GND, SCL, SDA, ADDR, ALRT, A0, A1, A2, A3 (Adafruit order), with the module board lying on the side marked by the engraved outline.')
w('- **SERVO1/2**: S, +, − (signal, 5.8 V, GND), engraved next to the pins. **SOIL1**: V, G, A (3.3 V, GND, analog out). **TB1/TB2**: + and − engraved.')
w('- **J1** is a keyed 2×20 shrouded box header (2.54 mm, IDC). Fit it with its pin-1 arrow on the engraved pin-1 triangle. Use a standard 40-way IDC ribbon (about 15 cm), red stripe = pin 1 at both ends.\n')
w('## Swapping the Pi (power off)\n')
w('The Pi is never soldered to anything: it is held by 4 screws on the deck and connected by one ribbon. Every Raspberry Pi with the 40-pin header uses the same pin-out, so no rewiring is needed.\n')
w('1. Switch the battery off (both buck converters lose power).')
w('2. Take the roof off (2 screws at the rear door, then slide it back out of the cockpit lip).')
w('3. Unplug the ribbon from the Pi, unscrew the Pi (4 × M2.5) and lift it out.')
w('4. Screw in the new Pi on the deck: **Pi 3 / 4 / 5** use the two GPIO-side holes plus the two outer holes; **Pi Zero / Zero 2 W** use the GPIO-side holes plus the two inner holes. The GPIO header lands in the same place on every model, along the engraved bar, pin 1 at the front.')
w('5. Plug the ribbon in with the red stripe on pin 1 (the corner nearest the engraved PIN 1), refit the roof, switch on.')
w('6. Copy your SD card over, or use one SD image per Pi. The board does not care which Pi it is; the Pi is powered through J1 pins 2/4 from TB1, so do not plug USB power in at the same time.\n')
w('## Wiring order\n')
w('1. Fit and solder the headers, the J1 box header and the terminal blocks from the top.')
w('2. Flip the board and follow `tarlAI_wiring_bottom.png`. Press bare or insulated 22–24 AWG solid wire into each coloured channel and solder it to the pin tails at both ends. Do 5.8 V and GND first.')
w('3. Fit the top jumpers: wire from hole A along the top groove to hole B, then solder underneath to the channel wires.')
w('4. Check continuity with a multimeter between TB1+, TB2+, the 3.3 V pins and GND before plugging in the ribbon.\n5. Bolt the board in, add the spacers and the deck, screw the Pi to the deck and plug the ribbon in.')
open(OUT+'/README.md','w').write('\n'.join(L)+'\n'); print('readme ok',len(L))
