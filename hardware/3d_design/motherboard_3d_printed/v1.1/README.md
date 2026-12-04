# TarlAI Rover Motherboard v1.1 — 3D-printed carrier board (ribbon-cable Pi)

Single-sided printed carrier plate (85 × 65 × 3 mm) that connects any 40-pin Raspberry Pi (Zero 2 W, 3, 4 or 5) by a 40-pin IDC ribbon cable to a DRV8833 motor driver, an ADS1115 ADC, two MG90S pan/tilt servos, a capacitive soil sensor and two isolated power rails. Wires are 22–24 AWG solid core pressed into 1.5 × 1.5 mm channels on the underside. It bolts onto the floor of the tarlAI chassis (the +20 mm wide / +15 mm tall version).

## Files

- `tarlAI_motherboard.stl` — Printable board (standoffs included).
- `tarlAI_motherboard.scad` — OpenSCAD source that rebuilds the same plate: hole list, channel list, jumper list, labels. Edit and re-render. Use OpenSCAD 2024+ with the Manifold backend (Preferences → Advanced); the old CGAL engine takes many minutes on the ~300 channel slots.
- `tarlAI_base_motherboard.stl` — Chassis base with the 4 M3 holes for the board. Replaces tarlAI_base.stl; nothing else on it changed.
- `tarlAI_pi_deck.stl` — Pi deck: universal mounting plate above the motherboard (Pi 3/4/5 and Pi Zero hole patterns).
- `tarlAI_pi_deck_spacer_x4.stl` — 22 mm spacer tube; print 4.
- `tarlAI_motherboard_netlist.csv` — Pin-to-pin connection table (every pin, its net, function and X/Y).
- `tarlAI_motherboard_placement.csv` — Component placement: pin-1 X/Y, row direction, body outline, every pin coordinate.
- `tarlAI_motherboard_jumpers.csv` — Top-side jumper bridges (hole A → hole B).
- `tarlAI_wiring_bottom.png` — Wiring map of the channel side, drawn as you see it with the board flipped over.
- `tarlAI_wiring_top.png` — Component side with the top jumpers.
- `tarlAI_motherboard_preview.png` — Relief render of both faces.
- `tarlAI_motherboard_in_chassis.png` — Board and component envelopes in the chassis.

## Fit in the chassis

- The board lies flat on the base floor between the wall lugs, centred: board X runs front→rear (X = 0 is the cockpit end, engraved **FRONT**), board Y runs left→right.
- Four 6 mm standoffs are printed on the underside. The Pi deck sits on four 22 mm spacers on the same holes, so one **M3 × 40 bolt** per corner goes up through base, board standoff, board, spacer and deck, with the nut on top of the deck. (Without the deck, M3 × 16 is enough.) The matching holes are in `tarlAI_base_motherboard.stl` at chassis (x, z) = (13.5, ±38.5) and (70.5, ±38.5); each standoff seats on solid plate, 3.0 mm from the nearest existing slot.
- Checked against base, both walls, cockpit, rear door and roof: zero overlap for the board and for height envelopes of every module (DRV8833 16 mm, ADS1115 14 mm, terminal blocks 11 mm, servo/soil plugs 12 mm, J1 with ribbon plug 18 mm), the deck, the spacers, a Pi 4 envelope (the tallest supported Pi, USB/Ethernet 17.5 mm) and the ribbon fold. The Pi 4 envelope tops out at y = 73.2 mm; the roof underside is at 77.5 mm.
- Board top sits 25.7 mm above the ground plane of the chassis model (base top 16.7 mm + 6 mm standoff + 3 mm board).

## Printing

- Print **top face down** on the bed: channels, jumper landing holes and standoffs then face up and need no supports.
- PETG or ASA rather than PLA, so tack soldering does not soften the plate. 0.2 mm layers, 4 walls, 40 % infill or more.
- Holes are nominal: 1.0 mm for header pins, 1.3 mm for the 5.08 mm screw-terminal pins (their pins are thicker than 1.0 mm), 1.0 mm for jumper holes, 3.2 mm for M3. Printers usually shrink small holes, so run a 1.0 mm drill through if a pin will not seat.

## Verification (computed on the real channel geometry)

- Shorts between nets (bottom channels, top jumpers, holes): **0**
- Every net fully connected: **yes**; 5.1 V, 5.8 V, 3.3 V and GND never share a channel or hole.
- 5.8 V actuator rail to the nearest 5.1 V / 3.3 V / I²C / analog channel or pin: **13.74 mm** edge to edge (spec ≥ 4.0 mm).
- Thinnest printed wall between two different channels: 1.04 mm; between a channel and another net's hole: 1.14 mm.
- All component holes are on the 2.54 mm grid: x = 0.59 + 2.54·i, y = 0.75 + 2.54·j.

## Netlist

| Net | Class | Pins |
|---|---|---|
| 5V1 | Rail 1 logic 5.1 V | TB1.+ (+), J1.2 (5V), J1.4 (5V) |
| 5V8 | Rail 2 actuator 5.8 V | TB2.+ (+), U1.VM (VM), SERVO1.V+ (V+), SERVO2.V+ (V+) |
| 3V3 | Rail 1 logic 3.3 V | J1.1 (3V3), J1.17 (3V3), U2.VDD (VDD), SOIL1.VCC (VCC), U1.EEP (EEP) |
| GND | Common star ground | TB1.- (-), TB2.- (-), J1.6 (GND), J1.9 (GND), J1.14 (GND), J1.20 (GND), J1.30 (GND), J1.34 (GND), J1.39 (GND), U1.GND (GND), U2.GND (GND), U2.ADDR (ADDR), SERVO1.GND (GND), SERVO2.GND (GND), SOIL1.GND (GND) |
| SDA | I2C | J1.3 (GPIO2 SDA), U2.SDA (SDA) |
| SCL | I2C | J1.5 (GPIO3 SCL), U2.SCL (SCL) |
| SOIL_A0 | analog | SOIL1.AOUT (AOUT), U2.A0 (A0) |
| PAN | signal | J1.32 (GPIO12 PWM0), SERVO1.SIG (SIG) |
| TILT | signal | J1.33 (GPIO13 PWM1), SERVO2.SIG (SIG) |
| AIN1 | signal | J1.16 (GPIO23), U1.AIN1 (AIN1) |
| AIN2 | signal | J1.18 (GPIO24), U1.AIN2 (AIN2) |
| BIN1 | signal | J1.13 (GPIO27), U1.BIN1 (BIN1) |
| BIN2 | signal | J1.15 (GPIO22), U1.BIN2 (BIN2) |
| MTR_L1 | signal | U1.AOUT1 (AOUT1), TB3.1 (1) |
| MTR_L2 | signal | U1.AOUT2 (AOUT2), TB3.2 (2) |
| MTR_R1 | signal | U1.BOUT1 (BOUT1), TB4.1 (1) |
| MTR_R2 | signal | U1.BOUT2 (BOUT2), TB4.2 (2) |

J1 numbering is standard top-down Raspberry Pi numbering (pin 1 = 3.3 V, pin 2 = 5 V). The board carries an engraved ring next to pin 1 of every part. U2 ADDR is tied to GND, which sets I²C address 0x48.

## Top-side jumper bridges

Every other connection is routed in one layer. A fully planar route is impossible with this netlist: J1 puts GND pins between AIN1/AIN2 and PAN, and the two 3.3 V pins (1 and 17) sit on either side of the BIN pins, so at least about 5 crossings are forced. The placement and routing search got it down to the 8 below (where two jumpers end at the same hole, both wires go through it). Each jumper is a short piece of wire on the top face in a 0.8 mm groove, going down through the two holes into the bottom channels. No jumper runs under a terminal block, header or the J1 box header, so every part still sits flat. No jumper of the 5.8 V rail comes within 4 mm of a logic line.

| Jumper | Net | Hole A (X, Y) | Hole B (X, Y) | Length |
|---|---|---|---|---|
| JP1 | 5V8 | 10.75, 31.23 | 5.67, 31.23 | 5.1 mm |
| JP2 | 3V3 | 43.77, 46.47 | 66.63, 33.77 | 26.2 mm |
| JP3 | 3V3 | 79.33, 26.15 | 66.63, 33.77 | 14.8 mm |
| JP4 | 3V3 | 18.37, 10.91 | 53.93, 15.99 | 35.9 mm |
| JP5 | GND | 51.39, 31.23 | 56.47, 31.23 | 5.1 mm |
| JP6 | GND | 43.77, 33.77 | 51.39, 33.77 | 7.6 mm |
| JP7 | GND | 25.99, 33.77 | 31.07, 33.77 | 5.1 mm |
| JP8 | AIN2 | 20.91, 23.61 | 33.61, 23.61 | 12.7 mm |

## Component placement (mm, origin = bottom-left corner of the top face)

| Ref | Part | Pin 1 (X, Y) | Row direction |
|---|---|---|---|
| J1 | 2x20 keyed box header (40-pin IDC ribbon to the Pi) | 66.63, 41.39 | -Y (270 deg) |
| TB1 | 5.1V logic power in (LM2596 #1) | 79.33, 49.01 | +Y (90 deg) |
| TB2 | 5.8V actuator power in (LM2596 #2) | 5.67, 43.93 | +Y (90 deg) |
| TB3 | Left track TT motor out | 5.67, 21.07 | -Y (270 deg) |
| TB4 | Right track TT motor out | 15.83, 5.83 | +X (0 deg) |
| U2 | ADS1115 16-bit ADC breakout | 79.33, 23.61 | -X (180 deg) |
| SOIL1 | Capacitive soil moisture sensor | 69.17, 33.77 | -Y (270 deg) |
| SERVO1 | Pan servo MG90S | 28.53, 31.23 | -X (180 deg) |
| SERVO2 | Tilt servo MG90S | 10.75, 33.77 | +X (0 deg) |
| U1 | DRV8833 dual motor driver breakout | 28.53, 26.15 | -X (180 deg) |

Terminal blocks TB1–TB4 all sit on the board edge. The motor driver, servos, 5.8 V input and motor outputs are grouped at the front; the ADS1115, soil sensor and 5.1 V input are at the rear, away from the motor and servo headers.

## Pin orders I assumed — check against your modules

- **U1 DRV8833**: header A (pins 1→6) = VM, GND, AIN1, AIN2, BIN1, BIN2. Header B (pins 1→6) = AOUT1, AOUT2, BOUT1, BOUT2, EEP (nSLEEP), ULT/FAULT (not connected). Header B is 12.7 mm from header A, to the left when looking from A pin 1 toward A pin 6. Breakout boards differ, so compare with yours before soldering. If yours differs, change the names in `place.py` and re-route.
- **U2 ADS1115**: VDD, GND, SCL, SDA, ADDR, ALRT, A0, A1, A2, A3 (Adafruit order), with the module board lying on the side marked by the engraved outline.
- **SERVO1/2**: S, +, − (signal, 5.8 V, GND), engraved next to the pins. **SOIL1**: V, G, A (3.3 V, GND, analog out). **TB1/TB2**: + and − engraved.
- **J1** is a keyed 2×20 shrouded box header (2.54 mm, IDC). Fit it with its pin-1 arrow on the engraved pin-1 triangle. Use a standard 40-way IDC ribbon (about 15 cm), red stripe = pin 1 at both ends.

## Swapping the Pi (power off)

The Pi is never soldered to anything: it is held by 4 screws on the deck and connected by one ribbon. Every Raspberry Pi with the 40-pin header uses the same pin-out, so no rewiring is needed.

1. Switch the battery off (both buck converters lose power).
2. Take the roof off (2 screws at the rear door, then slide it back out of the cockpit lip).
3. Unplug the ribbon from the Pi, unscrew the Pi (4 × M2.5) and lift it out.
4. Screw in the new Pi on the deck: **Pi 3 / 4 / 5** use the two GPIO-side holes plus the two outer holes; **Pi Zero / Zero 2 W** use the GPIO-side holes plus the two inner holes. The GPIO header lands in the same place on every model, along the engraved bar, pin 1 at the front.
5. Plug the ribbon in with the red stripe on pin 1 (the corner nearest the engraved PIN 1), refit the roof, switch on.
6. Copy your SD card over, or use one SD image per Pi. The board does not care which Pi it is; the Pi is powered through J1 pins 2/4 from TB1, so do not plug USB power in at the same time.

## Wiring order

1. Fit and solder the headers, the J1 box header and the terminal blocks from the top.
2. Flip the board and follow `tarlAI_wiring_bottom.png`. Press bare or insulated 22–24 AWG solid wire into each coloured channel and solder it to the pin tails at both ends. Do 5.8 V and GND first.
3. Fit the top jumpers: wire from hole A along the top groove to hole B, then solder underneath to the channel wires.
4. Check continuity with a multimeter between TB1+, TB2+, the 3.3 V pins and GND before plugging in the ribbon.
5. Bolt the board in, add the spacers and the deck, screw the Pi to the deck and plug the ribbon in.
