# tarlAI 3D design

Everything that gets 3D-printed. The electronics boards are in `../pcb_design/`; where the two meet (board
size, mounting holes, battery position) is described in `../README.md` under "Shared interface".

## Versions

| Part | Version | Status | Folder |
|---|---|---|---|
| Chassis body | v1.0 widened body | Superseded by v1.1 | `chassis/v1.0_widened_body/` |
| Chassis body | **v1.1 pan-tilt roof** | **Current** | `chassis/v1.1_pantilt_roof/` |
| Motherboard | v1.0 / v1.1 3D-printed "PCB" | Abandoned (switched to perfboard) | `motherboard_3d_printed/` |
| Generator scripts | - | Source for everything above | `tools/` |

## Chassis (`chassis/`)

Remodel of the EdRover / EdwardRC body into a bigger electronics carrier, with all "EdwardRC" text replaced by "tarlAI".

- **v1.0**: 20 mm wider (symmetric) and 15 mm taller, length unchanged. Wall files keep their original shape (only
  the text changed). Side gaps above the walls closed. `tarlAI_assembly_preview_DO_NOT_PRINT.stl` is for viewing only.
- **v1.1**: same body, roof with mounting holes for the pan-tilt head. Holes only, flush with the roof surface
  (a raised pad was rejected because it is harder to print). Cockpit text is raised 1 mm.
- Frame used by the scripts: x = width, y = up, z = length, cockpit at -z.

## Motherboard, 3D-printed (`motherboard_3d_printed/`)

An early idea: an 85 x 65 mm printed plate with wire channels on the underside instead of a perfboard. It was
designed for different parts (DRV8833 driver, capacitive soil sensor) and dropped in favour of the perfboard.
Kept for history; each version folder has its own README. Do not build the board itself.

One useful piece: `v1.1/tarlAI_base_motherboard.stl` is the chassis base with 4 M3 holes added for that plate. The
hole positions are for the old plate, not the PCB, but it shows how holes were added to the base.

## Open items (pick up here)

1. ~~**Make the board fit.**~~ **Done (2026-12):** the battery holder lies flat on the floor and the PCB sits
   above it on 23.5 mm screw posts, XT60 edge toward the cockpit, Pi end toward the rear door. Details and the
   height limits the PCB must keep are in `../README.md` -> "Shared interface". Checked with
   `tools/chassis/battery_stack_check.py` (no overlaps with any v1.1 part); drawing in
   `chassis/battery_stack_v1.1.png`. **Before printing posts, measure the real holder: it must be at most
   21 mm tall** (and about 80 x 42 mm). The fit is tight (about 1 mm at the Pi end under the rear roof tabs and
   at the XT60 plugs under the cockpit slope).
2. **Screw posts for the PCB.** The base has none yet. Hole positions and the 5.5 mm keep-out are in
   `../README.md`. Post height 23.5 mm; centres in the chassis frame at x = 10.5 / 73.5 and
   z = -36.5 / 26.0 (see `battery_stack_check.py`). Also add low guide rails for the battery holder
   (x 21 ... 63, z -20 ... 60) so it can slide out through the rear door. Leave clear space at the board's XT60 edge for plugs and cables.
3. **Tell the PCB chat how much room there is.** The PCB could grow to 100 mm wide at the same price if the
   chassis allows it. Measure the free floor area once the battery position is decided and record it in
   `../README.md`.

## Regenerating the files (`tools/`)

The scripts were run in a Linux container with absolute paths under `/home/claude/work/`; adjust paths before
re-running.

- `tools/chassis/`: `battery_stack_check.py` (battery / PCB fit check, open item 1), trimesh + manifold3d mesh edits (`build*.py`, `retext*.py`, `ptmount.py`), Orbitron fonts
  for the text, `verify*.py` for mesh checks, `render.py` / `sideview.py` for preview images.
- `tools/motherboard_3d_printed/`: the abandoned printed-board generator (OpenSCAD output via `scad.py`).
