# tarlAI hardware

The hardware work is split into two areas. Each one gets its own Claude Code chat.

| Folder | What is in it | Chat |
|---|---|---|
| [`3d_design/`](3d_design/README.md) | Chassis body (STL), the abandoned 3D-printed motherboard, mesh scripts | **3D design chat** |
| [`pcb_design/`](pcb_design/README.md) | Perfboard (as built + soldering guide), PCB v1.0 (KiCad + Gerbers), board scripts | **PCB design chat** |

Each folder has a `README.md` (what is there, versions, open items) and a `CLAUDE.md` (scope rules for the
chat working in it). The firmware is in `rover/` and `desktop/`; the pin map it follows is the root `CLAUDE.md`.

These files were generated with Claude (Anthropic) in a chat session and moved here so work can continue in
Claude Code.

## Shared interface between the two chats

The two areas only meet where the board sits in the chassis. If either chat changes something in this
section, it updates this section in the same commit, so the other chat sees it.

**The PCB as the chassis has to hold it (PCB v1.1, not ordered yet; same outline and holes as v1.0):**

- Outline 70 x 100 mm, 1.6 mm thick, 2 mm corner radius. Coordinates below are mm from the top-left corner,
  seen from the parts side, with the Pi end at the top.
- 4 x M3 mounting holes at (3.5, 34), (66.5, 34), (3.5, 96.5), (66.5, 96.5). Copper keep-out 5.5 mm diameter
  around each, so a 5.5 mm standoff or screw post fits.
- 4 x M2.5 holes for optional 11 mm standoffs under the Pi at (6, 4), (64, 4), (6, 27), (64, 27).
- The Raspberry Pi Zero 2 W plugs in face-down on a 2x20 female header and covers the top ~30 mm of the board.
- 2 x XT60 connectors (left motor, right motor) sit along the **bottom 70 mm edge** (the short edge opposite the
  Pi, XT60s at y = 84 mm from the top) and the plugs go in from that edge, so that edge needs clear space for the
  XT60 plugs and cables.
- **Battery (from PCB v1.1): no connector on the board.** The 2 battery wires are soldered onto 2 flat pads on the
  top at the bottom edge, x 44.5-48 (BAT+) and 51.7-55.3 (GND), y 93.45-99.45 (0.55 mm from the edge), where the
  battery XT60 used to be; the plug is at the other end of that lead. The wires leave straight off the bottom
  edge, between the right-motor XT60 and the corner screw hole.
- Servo headers (pan, tilt, lift) are mid-left, and the soil sensor socket is on the right side; those cables
  leave from the top of the board.
- Parts on top stand roughly 15-20 mm tall (modules on female headers, 470 uF capacitors). The bottom is flat
  (only solder joints).

**The chassis as the PCB has to fit into (chassis v1.1):**

- The floor behind the 2 x 18650 battery holder is only about 8.2 x 7.3 cm, so a 7 x 10 cm board does not fit
  there. Either the battery holder moves (under the board on standoffs, or on the roof), or the board shrinks.
- The chassis base has no screw posts for the PCB's M3 holes yet.
- PCBWay charges the same up to 100 x 100 mm, so the board could grow to 100 mm wide **if** the chassis has
  room. The PCB chat needs this measurement before adding expansion headers.

Who does what: the 3D chat decides where the board and battery go and adds the screw posts; the PCB chat
keeps the hole positions above, or tells the 3D chat (by updating this section) if they change.
