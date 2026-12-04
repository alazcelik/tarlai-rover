# PCB design chat - scope

This chat works on the tarlAI rover's electronics boards: the as-built perfboard (reference only) and the PCB.

- Read `hardware/pcb_design/README.md` first (versions, checks, open items), then `hardware/README.md` ->
  "Shared interface".
- Work only inside `hardware/pcb_design/`. Do not edit `hardware/3d_design/`, `rover/` or `desktop/`; another chat
  owns the chassis.
- The GPIO pin map in the root `CLAUDE.md` is fixed: the firmware and the soldered perfboard both follow it. A new
  PCB may add connections on free GPIOs, but never moves an existing one.
- The one shared file is `hardware/README.md`. If the board outline, mounting holes or connector edge changes,
  update its "Shared interface" section in the same commit.
- Never overwrite a released version. A changed PCB goes in `pcb/v1.1/` (with its own tools folder), and the version
  table in `pcb_design/README.md` marks which one is current. `perfboard/v2.0_as_built/` describes a soldered board,
  so it only changes if the physical board changes.
- Before calling a PCB ready to order, run all four checks: KiCad DRC, `verify_pcb.py`, `gerber_check.py`, and
  drill hits = pads + vias.
