# tarlAI PCB design

The electronics boards: the perfboard the robot runs on today and the PCB that will replace it. The chassis is
in `../3d_design/`; where the two meet (board size, mounting holes, battery position) is described in
`../README.md` under "Shared interface". The GPIO pin map is in the root `CLAUDE.md` and must not change.

## Versions

| Part | Version | Status | Folder |
|---|---|---|---|
| Perfboard | v1.0 first layout (board cut to 24x26 holes) | Never built | `perfboard/v1.0_first_layout/` |
| Perfboard | **v2.0 as built** | **Built - this is what the robot runs on now** | `perfboard/v2.0_as_built/` |
| PCB | **v1.0** | **Designed and checked, NOT ordered yet** | `pcb/v1.0/` |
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

## Open items (pick up here)

1. **Before ordering the PCB: measure an MP1584 module.** The footprint assumes pad centres 7.62 mm apart
   (IN+ to IN-) and 15.24 mm from the IN pair to the OUT pair. If it is more than ~0.5 mm off, fix
   `mp()` in `tools/pcb_v1.0/fpgen.py` and re-run.
2. **Expansion headers (undecided).** Proposed for the PCB because it can only be ordered once: 2-3 I2C headers,
   ADS1115 A1-A3 analog headers with optional 5 V divider resistors, a battery-voltage divider on an ADS input,
   a GPIO header (GPIO4/5/6/13/17/19/22/26/27 + 3V3/5V/GND, with a 4.7 k pull-up spot on GPIO4 for 1-Wire),
   a UART header (GPIO14/15) for GPS or LiDAR, a 4th servo header, a battery fuse, a shutdown button and a
   status LED. PCBWay prices up to 100 x 100 mm the same, so the board could grow to 100 mm wide if the chassis
   allows. Waiting on: free room in the chassis (the 3D chat records it in `../README.md`) and which additions
   to include.
3. **Safety.** No reverse-polarity protection on the board; check battery polarity. An inline fuse on the battery
   is recommended. Never power the Pi from USB while the battery is on (both micro-USB ports share the 5 V rail).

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
