# tarlAI project memory

What a new chat needs to know that is not a pin number or a file list: who I am working with, how we got
here, what was decided and why, and the mistakes not to repeat. Written at the end of the long design chat
(Nov-Dec 2026) that produced everything in `hardware/`. Hardware facts live in `CLAUDE.md` and the
`hardware/` READMEs; this file is the story and the habits around them.

## Working with the owner

- A student in Türkiye (Europe/Istanbul time) building this on their own. A biology teacher looks over the code.
  They write short, casual messages ("bro", "gng", typos). Answer the same way: plain words, short, friendly.
- New to electronics and soldering, learning fast. When something was "way too complicated", what worked was
  **one picture per step, in soldering order**, with hole names (column letter + row number) for every wire.
- They build while we talk, so the physical board can be ahead of the design. When they report a difference
  ("the servo header is at N, not M"), **change the design to match the board**, never ask them to re-solder,
  and never move anything they already soldered (the Pi socket was soldered first and is fixed).
- They count rows from the top and catch real mistakes (the board has 31 rows, not 30; the TB6612 is 6 holes
  wide, so its inner row is column H, not I). Take their counts seriously and re-check against them.
- Wiring rules they set: no bare wires, no splices, every wire goes from exactly one pin to one other pin, at most
  3 wire ends on one pin. Thick wire for battery / 5 V / ground, thin wire for signals.
- Things in Türkiye: buy locally where possible; for PCBs use PCBWay Türkiye (pcbwaytr.com), because since
  6 Feb 2026 every import needs a customs declaration. Prices in TL when it matters.
- They decided **not** to submit to Hack Club (Fabricate/Blueprint limit AI-made design files). Don't bring it up
  again unless they do.

## How the project got here (in order)

1. **Chassis.** Started from the EdRover body by EdwardRC. Made it 20 mm wider and 15 mm taller so the
   electronics fit, replaced the EdwardRC text with tarlAI (v1.0), then added pan-tilt mounting holes in the
   roof (v1.1, holes only because a raised pad prints worse).
2. **3D-printed motherboard** (printed plate with wire channels, designed for a DRV8833 and a capacitive soil
   sensor). Abandoned for a perfboard.
3. **Perfboard v1.0**: first layout, never built.
4. **Perfboard v2.0**: designed around their own photo of where the parts sat, wiring underneath. Re-drawn many
   times while they built it (31 rows, TB6612 inner row H, regulators 4 holes wide, servo headers moved to N-P on
   rows 25/27/29). This is the board the robot runs on now, and the pin map in `CLAUDE.md` comes from it.
5. **Code.** Written in a separate Claude Code session from `PROMPT.md`: `rover/` (Pi: motors, servos, soil,
   camera, web control) and `desktop/` (leaf health checker). For a while there was also an `AGENTS.md` for
   Antigravity; Claude Code is the tool now.
6. **PCB v1.0.** They found perfboard soldering too hard and asked for a real PCB: female headers for everything
   (hot-swap), XT60 for motors and battery, zero SMD. Designed and checked four ways, **not ordered**. When they
   said "connections are missing", they were there through the ground pour; the Gerber connectivity check proved
   it. The soil socket was turned into a horizontal row after they spotted it sideways.
7. **Moved to the repo** (Dec 2026): everything versioned under `hardware/`, split into `3d_design/` and
   `pcb_design/`, each meant for its own chat.

## Lessons from mistakes made along the way

- Verify against the real board, not just against my own files. Several errors only showed up when they built it.
- Re-render, then verify. A checker once read a stale file and reported "all OK".
- After any design change, re-check the whole netlist, not just the part that changed.
- On Raspberry Pi OS, plain `pip install` fails (system Python is managed by apt). Use the venv made with
  `--system-site-packages`, as `CLAUDE.md` says.
- The PCB can only be ordered once (min 5 boards): measure parts before ordering, add expansion headers now.

## Where things stand (Dec 2026)

- Robot: perfboard v2.0 built, code in `rover/` and `desktop/`.
- Next for 3D: decide where the battery holder goes so a 70 x 100 mm PCB fits, add screw posts.
- Next for PCB: they measure their MP1584 module; then decide expansion headers and board size (up to 100 x 100 mm
  costs the same) once the chassis room is known. See the two READMEs in `hardware/`.
- They'll send a photo when the rover rolls.
