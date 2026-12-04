# tarlAI PCB design

The electronics boards: the perfboard the robot runs on today and the PCB that will replace it. The chassis is
in `../3d_design/`; where the two meet (board size, mounting holes, battery position) is described in
`../README.md` under "Shared interface". The GPIO pin map is in the root `CLAUDE.md` and must not change.

## Versions

| Part | Version | Status | Folder |
|---|---|---|---|
| Perfboard | v1.0 first layout (board cut to 24x26 holes) | Never built | `perfboard/v1.0_first_layout/` |
| Perfboard | **v2.0 as built** | **Built - this is what the robot runs on now** | `perfboard/v2.0_as_built/` |
| PCB | v1.0 | Designed and checked, never ordered (superseded by v1.1) | `pcb/v1.0/` |
| PCB | **v1.1** = v1.0 + logos + XT30 connectors + battery-voltage divider | **Current. Designed and checked, NOT ordered yet** | `pcb/v1.1/` |
| Generator scripts | - | Source for everything above | `tools/` |

## Perfboard v2.0 - as built (`perfboard/v2.0_as_built/`)

The board in the robot today. 7 x 9 cm perfboard, **26 columns (A-Z) x 31 rows**, row 1 = the edge under the Pi,
named as seen from the component side. Row 31 is unused.

- `tarlAI_perfboard_v2.0.pdf`: placement, wiring from both sides, power diagram, wire list, build notes.
- `soldering_steps/`: the 21-picture step-by-step guide (step 0 = how to read hole names, 1-8 parts, 9-19 wires,
  20 test). This is the version that matches the board as built.
- 42 wires, all insulated, each from one pin to one other pin (no bare wires, no splices). Max 3 wire ends per pin.
- Changes made during the build (all reflected in the files): TB6612 inner pin row is column **H** (rows are 6
  holes apart, not 7); servo headers at **N-P** on rows **25 / 27 / 29** (N = -, O = +, P = signal); MP1584
  regulators are **4 holes wide** (Pi regulator B-E, servo regulator H-K, turned 180 degrees so its output faces the servos).
- The hole-by-hole net table in the root `CLAUDE.md` ("Wiring reference") matches this board.

## PCB v1.0 (`pcb/v1.0/`) - not ordered yet

2-layer, 70 x 100 mm, **through-hole only** (no SMD). Same circuit and **same GPIO pin map** as the perfboard, so the
firmware does not change.

- Every module plugs into female headers: Pi Zero 2 W (2x20, Pi plugs in face-down, SD card toward the left edge),
  TB6612 (2 x 1x8, 15.24 mm apart), ADS1115 (1x10), soil sensor (1x4 horizontal row: VCC GND DO AO), each MP1584
  on 4 single female sockets. Servos use 1x3 male headers (servo plugs are female).
- XT60 connectors: battery = XT60PW **male** on the board (battery cable needs a female XT60), motors = XT60PW
  **female** (motor cables need male XT60s). Motor polarity only sets direction; flip it in software
  (`INVERT_LEFT` / `INVERT_RIGHT`).
- 2 x 470 uF 16 V caps (C1 battery, C2 servo 5 V). Ground copper fill on both layers + stitching vias.
  Track widths: 1.5 mm battery/ground, 1.2 mm motors, 1.0 mm 5 V / 3.3 V, 0.3 mm signals.
- 4 x M3 board holes and 4 x M2.5 Pi standoff holes: positions in `../README.md` -> "Shared interface".
- `fabrication/tarlAI_pcb_v1.0_gerbers.zip`: upload as-is. Order settings: 2 layers, FR-4, 1.6 mm, 1 oz copper,
  HASL lead-free, 70 x 100 mm, quantity 5. Gerbers are exported without X2 attributes and without aperture macros
  for maximum fab compatibility.
- `kicad/`: KiCad 7 project (open `tarlAI_pcb_v1.0.kicad_pro`). There is **no schematic**; the board was generated
  directly from a netlist in `tools/pcb_v1.0/build.py`.
- `images/tarlAI_pcb_v1.0_connection_map.png`: connectivity read back from the Gerber copper itself (same colour =
  connected).

Checks passed on the final files: KiCad DRC 0 errors / 0 unconnected pads (remaining warnings are library-path
notices and XT60 silk at the board edge, which is intentional overhang); independent pad-by-pad netlist check
(`verify_pcb.py`); connectivity rebuilt from the rasterised Gerbers + drill file matches all 20 nets exactly
(`gerber_check.py`); drill hits = pads + vias.

## PCB v1.1 (`pcb/v1.1/`) - current, not ordered yet

PCB v1.0 with three changes. Everything else in the v1.0 section above still applies (order settings, hole
positions); `compare_with_v1.0.py` proves that copper, mask and drills changed only along the bottom edge (connectors) and in the divider area.

1. **Logos** on the top silkscreen, placed where they stay visible when the roof is opened and every module is
   plugged in, plus a raspberry marking where the Pi goes.
2. **All three XT60s -> plain XT30s, standing upright at the bottom edge** (owner's request: XT60 is overkill and
   wastes room). A TT motor pulls well under 1 A (stall ~1.5 A), the whole robot a few amps; an XT30 is rated 15 A+.
   They are the ordinary XT30 cable connectors (Robocombo "XT30 Li-Po Konnektor Takim", male 12 x 11 x 6 mm,
   female 13 x 11 x 6 mm, contacts 2 x 6 mm) soldered straight into the board, so **the plugs go in from above**.
   KiCad's footprint for that connector (AMASS XT30U vertical): pins 5 mm apart, **2.7 mm plated holes** so the
   solder cups drop in, 4 mm pads. Pin row at y 97 (mm from the top-left corner); the plastic body (10.2 x 5.2 mm, checked
   against the XT30 drawing) reaches y 99.65, 0.35 mm inside the edge; the copper stays 1 mm from it.
   - J6 battery: XT30 **male** on the board (the battery lead gets the female, so a live plug never has bare
     pins), pins x 47.35 (BAT+, marked +) and 52.35 (GND, marked -).
   - J7 left motor: XT30 **female**, pins x 13 (AO2) and 18 (AO1). J8 right motor: XT30 **female**, pins x 29
     (BO1) and 34 (BO2). Each motor lead gets an XT30 **male** plug. Motor polarity only sets direction: flip it
     with INVERT_LEFT / INVERT_RIGHT in the code; the pins are chosen so no tracks cross.
   - XT30s are D-shaped, so the battery plug only goes in one way: wire the battery lead's female XT30 with its
     + to the side marked + on the board, and check with a multimeter before plugging in the first time.
   - The v1.0 tracks are kept up to where they bent into the XT60 pins and only extended straight down to the
     new pins; labels BATTERY 2S / MOTOR LEFT / MOTOR RIGHT moved just above the connectors. Eleven ground
     stitching vias in the way were removed. Script: `tools/pcb_v1.1/connectors_xt30.py`.
3. **Battery-voltage divider on ADS1115 A1** (R1, R2, C3). The MP1484EN regulators that replace the burned MP1584s
   need at least ~7 V in, so the code has to know when the 2S pack gets low.
   BAT+ - R1 22k - A1 - R2 10k - GND, plus C3 100 nF from A1 to GND (smooths motor noise). A1 = battery / 3.2:
   8.4 V -> 2.63 V, 7.0 V -> 2.19 V, 6.0 V -> 1.88 V, inside the gain-1 range and below 3.3 V; it draws 0.26 mA
   all the time (about 0.1 % of a 2500 mAh pack per hour). **In the code: `battery_volts = A1_volts * 3.2`**
   (22k, not 20k: 20k is hard to find locally, 22k is a standard value.)
   (calibrate once against a multimeter: 1 % resistors give up to ~1.5 % error). Stop the robot below ~7.0 V.
   All three are through-hole, in the free strip at the right edge between the soil socket and the servo
   regulator: R1 and R2 stand vertically (x 64.6 and 67.9, y 48.84-59.0), C3 at x 58.8 (y 48.84-51.34). The sense
   line runs on the bottom straight down from A1 and right along y 48.84 under the ADS1115 module; R1 takes BAT+
   from the BAT+ bottom track at y 59. Eight ground stitching vias in the way were removed. Script:
   `tools/pcb_v1.1/battery_divider.py`.

| Logo | Size | Where (mm from the top-left corner, parts side) |
|---|---|---|
| tarlAI leaf + name | 13.5 x 17.9 mm | left middle, under the TB6612, above MOTOR LEFT (replaces the old "tarlAI rover board v1" text) |
| Yasemin Karakaya Bilim ve Sanat Merkezi (YK) | 11.4 x 11.4 mm | bottom right, above the battery XT30, next to ANKU |
| ANKU (Ankara Universitesi Gelistirme Vakfi Ozel Okullari) | 11.8 x 12.5 mm | bottom right corner, next to YK, above the corner screw hole |
| Raspberry Pi logo (picture from the owner) | 7.4 x 9.3 mm | inside the Pi outline, under "PLUGS IN FACE DOWN"; hidden once the Pi is plugged in |

- Silkscreen is one colour (white), so each logo is a black/white version: ANKU's blue becomes bare board and its
  gold/white becomes ink; BILSEM's black background becomes bare board and every coloured part becomes ink; the
  tarlAI leaf is the one-colour mark from `branding/` (branch `main-p45r2q`), veins cut out of the leaf.
- At these sizes the fab's 0.15 mm minimum line is the limit: the tarlAI leaf and name, the ANKU emblem and the
  BILSEM figures and stars print clearly; the ring lettering of both school logos, the years (1996 / 1994) and the
  word "ANKU" on its ribbon are too small to read (ANKU swapped to the smallest spot at the owner's request).
- Ground stitching vias (0.4 mm holes) under the logos show as small dots. Left in on purpose: removing them
  would mean changing the copper there.
- Back (bottom silkscreen): "Alaz İhsan ÇELİK" in 4 mm letters in the empty space behind the Pi (KiCad's font has
  the Turkish letters), and "tarlAI rover board v1.1" at the bottom, just above the 3 XT30 pin rows
  ("all through-hole" dropped from the old text to fit).
- ANKU and YK are converted from a soft (grey) version of the picture, enlarged first and cut to black/white only
  at the final size, which keeps edges cleaner than thresholding the small source pictures.
- `logos/`: the source pictures (ANKU, BILSEM, Raspberry Pi) and the one-colour tarlAI SVGs the script reads.
- `fabrication/tarlAI_pcb_v1.1_gerbers.zip`: upload as-is, same order settings as v1.0.
- `images/tarlAI_pcb_v1.1_preview.png`: drawn from the Gerber files (top and bottom). The copper connection map of
  v1.0 (`pcb/v1.0/images/`) still applies, except that the XT60s are now XT30s and A1 now goes to the divider.

Checks passed on the final v1.1 files: KiCad DRC 0 errors / 0 unconnected pads (only the 21 library-path notices;
the XT60 silk-at-edge warnings left with the XT60s); `verify_pcb.py` no problems (101 pads, 21 nets);
`gerber_check.py` all 21 nets found in the Gerber copper, no extra connections; drill hits 290 plated = 103 pads +
187 vias, 8 unplated = 8 mounting holes; `compare_with_v1.0.py`: all copper / mask / drill changes inside the
battery corner, the motor-connector strip and the two divider boxes (outside them only ground-pour edges moved by < 0.1 mm, from KiCad 7.0.11
refilling the pour). The copper connection map in `pcb/v1.0/images/` is still right for every part except the
connectors (now XT30s) and the new divider.

## Open items (pick up here)

Next step is **PCB v1.2** (a new version; v1.1 stays as it is). Do items 1-4 together, re-check the whole netlist,
then print it 1:1 for the owner's paper test (item 5). The owner will not order before the parts have arrived and
fit the printout.

1. **Regulators: MP1484EN modules replace the burned MP1584s** (Robocombo "MP1484EN 3A 7-18V to 5V", fixed 5 V
   out, 7 V minimum in). Module size **22 x 17 x 4.2 mm** each (owner: take as given for now), solder pads in the
   4 corners, IN+ / IN- at one end, OUT+ / OUT- at the other. No drawing with pad positions exists online
   (checked EasyEDA, Orwintech, Kunkune, MPS; the MP1484EN itself is only the chip). Until measured, assume pad
   centres ~1.5 mm in from each edge: ~14 mm IN+ to IN-, ~19 mm IN to OUT. **When the parts arrive the owner
   measures IN+ to IN- and IN+ to OUT+ (centre to centre) and the hole size**; then fix the pads. The old
   footprint (`MP1584_Module_Female`, 7.62 x 15.24 mm pads, ~11 x 18 mm) is far too small: two new modules need
   about 36 x 22 mm side by side, which with item 2 probably means a wider board (item 4).
2. **New sockets decided by the owner (Dec 2026).** Parts that sit outside the chassis are on jumper wires, so
   their board side is a **male** header with the labels printed next to it:
   - Capacitive soil sensor v1.2 (Robocombo): **replaces J2** and the LM393 module. 3-pin male header in the
     order of its cable, GND / VCC / AOUT. VCC = SOIL_PWR (GPIO21), AOUT -> ADS1115 A0.
   - SHT30 air temperature / humidity (I2C 0x44, 3.3 V): 4-pin male header, VIN / GND / SCL / SDA (its order).
     Mounted outside on a cable (the Pi and regulators heat the air inside the chassis).
   - BZ-181 GPS (UART, u-blox, probably 115200 baud, SH1.0 4-pin plug): 4-pin male header in its plug order
     **5V / RX / TX / GND**. GPS RX <- GPIO14 (TXD, Pi pin 8), GPS TX -> GPIO15 (RXD, Pi pin 10), 5 V from 5V_PI.
     GPS TX measured by the owner: 3.3 V logic, so it wires straight to the Pi (no divider).
   - 0.96" OLED (SSD1306, I2C, probably 0x3C, 3.3 V): 4-pin male header **GND / VCC / SCL / SDA** (the owner's
     module, photo checked). Mounted outside the chassis on jumper wires.
   - I2C on the bus then: ADS1115 0x48, SHT30 0x44, OLED 0x3C. No clashes.
   - Suggested, not chosen: DS18B20 soil temperature (GPIO4 + 4.7k pull-up), BH1750 light (I2C 0x23),
     VL53L0X distance (I2C 0x29), MPU6050 tilt (I2C 0x68).
3. **XT30 holes.** 2.7 mm, from KiCad's XT30U footprint; body 10.2 x 5.2 mm and 5 mm pitch match the owner's XT30
   drawing. The drawing has no solder-cup diameter: when the parts arrive the owner checks the cups are at most
   ~2.5 mm; if not, enlarge the holes.
4. **Board size.** PCBWay prices up to 100 x 100 mm the same, so the board can grow to 100 mm wide if the chassis
   allows. Waiting on the free room in the chassis (the 3D chat records it in `../README.md`). Any outline or
   hole change goes into "Shared interface" there in the same commit.
5. **Paper test before ordering.** Make a 1:1 PDF of the parts side (pad holes, part outlines, labels, no copper
   fill) with a 50 mm scale bar, for printing on A4 at "Actual size". The owner glues it on cardboard, pokes
   the pad centres and test-fits every real part.
6. **Decided against (don't bring up again unless the owner does):** a fuse or reverse-polarity diode/MOSFET on
   the board (the owner uses a smoke stopper for the first power-ups; a Schottky would cost ~0.45 V, too much
   with the regulators' 7 V minimum); readable school-name text next to the ANKU / YK logos (logos stay as
   they are).
7. **Safety.** No reverse-polarity protection on the board: the XT30 is keyed, but wire the battery lead's female
   XT30 with + to the side marked + and check with a multimeter before the first plug-in. Never power the Pi from
   USB while the battery is on (both micro-USB ports share the 5 V rail).
8. **For the code chat** (`rover/`, not this chat's folder; the root `CLAUDE.md` still says no battery divider
   and the resistive sensor): battery_volts = A1 x 3.2, stop below ~7.0 V; capacitive soil sensor needs
   ~300-500 ms after GPIO21 goes HIGH and new SOIL_DRY_V / SOIL_WET_V; motor pins moved in v1.1, so check
   INVERT_LEFT / INVERT_RIGHT; GPS on the UART (enable serial hardware, serial console off).

## Ordering in Turkey

Since 6 February 2026 there is no duty-free limit for personal imports, so ordering directly from JLCPCB/PCBWay
means a full customs declaration. PCBWay Turkiye (pcbwaytr.com, ERKAR Elektronik, Izmir) handles customs and
delivers with VAT and shipping included; minimum order 5 boards, about 12-21 days.

## Regenerating the files (`tools/`)

The scripts were run in a Linux container with absolute paths under `/home/claude/work/`; adjust paths before
re-running.

- `tools/perfboard_v2.0/`: `layout3.py` (parts and nets), `route3.py` + `final_route.py` (A* router,
  `best.json` = chosen routing order), `check3.py` and `verify_independent.py` (netlist checks), `render3.py` (PDF),
  `steps.py` (soldering-step images).
- `tools/perfboard_v1.0/`: the first, never-built layout.
- `tools/pcb_v1.0/`: needs KiCad 7 (`pcbnew` Python module, `kicad-cli`) and Freerouting 1.9.0
  (`freerouting.jar` from its GitHub releases, run headless via `xvfb-run`). `run.sh` = footprints (`fpgen.py`)
  -> board (`build.py`) -> net classes (`netclass.py`) -> Specctra DSN -> Freerouting -> `finish.py` (route import
  via `ses_import.py`, ground fills, stitching vias, DRC). Hand-routed power and motor tracks are locked in
  `build.py`. `export.sh` writes Gerbers + drill files. Then run `verify_pcb.py`, `gerber_check.py` and
  `conn_map.py`.
- `tools/pcb_v1.1/`: KiCad 7 (`sudo apt install kicad` on Ubuntu 24.04 gives 7.0.11; its `kicad-cli` has no DRC,
  so DRC runs through `pcbnew.WriteDRCReport`), plus `potrace`, `librsvg2-bin`, `gerbv` and the Python packages
  `opencv-python-headless shapely scipy`. Paths are relative; run from that folder, in this order:
  1. `connectors_xt30.py`: v1.0 board -> v1.1 board, all 3 XT60s -> upright XT30s, track ends extended, pours
     refilled (needs the `kicad-footprints` apt package).
  2. `battery_divider.py`: R1/R2/C3 battery divider on ADS1115 A1.
  3. `add_logos.py`: logos on the top silkscreen of the v1.1 board.
  4. `export.sh`: Gerbers + drill zip.
  5. Checks: `compare_with_v1.0.py`, `verify_pcb.py ../../pcb/v1.1/kicad/tarlAI_pcb_v1.1.kicad_pcb`,
     `gerber_check.py` (also counts drill hits), and DRC.
  6. `render_preview.py`: the preview picture.
