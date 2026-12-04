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

**The PCB as the chassis has to hold it (PCB v1.0, not ordered yet):**

- Outline 70 x 100 mm, 1.6 mm thick, 2 mm corner radius. Coordinates below are mm from the top-left corner,
  seen from the parts side, with the Pi end at the top.
- 4 x M3 mounting holes at (3.5, 34), (66.5, 34), (3.5, 96.5), (66.5, 96.5). Copper keep-out 5.5 mm diameter
  around each, so a 5.5 mm standoff or screw post fits.
- 4 x M2.5 holes for optional 11 mm standoffs under the Pi at (6, 4), (64, 4), (6, 27), (64, 27).
- The Raspberry Pi Zero 2 W plugs in face-down on a 2x20 female header and covers the top ~30 mm of the board.
- 3 x XT60 connectors (left motor, right motor, battery) sit along the **bottom 70 mm edge** (the short edge
  opposite the Pi, checked in the KiCad file: XT60s at y = 84 mm from the top) and the plugs go in from that
  edge, so that edge needs clear space for the XT60 plugs and cables.
- Servo headers (pan, tilt, lift) are mid-left, and the soil sensor socket is on the right side; those cables
  leave from the top of the board.
- Parts on top stand roughly 15-20 mm tall (modules on female headers, 470 uF capacitors). The bottom is flat
  (only solder joints).

**The chassis as the PCB has to fit into (chassis v1.1 body, decided 2026-12):**

- **Battery position (decided): the 2 x 18650 holder lies flat on the floor and the PCB sits above it on
  4 screw posts.** The roof option was rejected: the pan-tilt head is there, the battery would be exposed to the
  weather, and the weight would sit high. Stacking keeps the heavy battery low and in the middle.
- Board orientation: long side along the robot, centred left/right (chassis x 7 ... 77 mm),
  **XT60 edge toward the front (cockpit), Pi end toward the rear door.** The rear door comes off to reach the
  SD card and to slide the battery holder out backward without unscrewing the board. The motor and battery
  cables plug in at the front and bend down into the empty floor space in front of the holder.
- Heights above the floor (floor = top of the base plate): battery holder 0 ... 21 mm, PCB underside 23.5 mm
  (= screw-post height), PCB top 25.1 mm. The roof underside is about 61 mm above the floor.
- The fit is tight; these limits must hold or the board hits the chassis:
  - Battery holder at most 21 mm tall (top of the cells included); solder joints / clipped leads on the PCB
    underside at most 1.5 mm.
  - Board top 0 ... 31 mm (Pi end): nothing taller than **13.5 mm** above the PCB top. The rear roof tabs come
    down to 1.3 mm above the Pi's back. Pi standoffs 11 mm, as planned.
  - Board top 31 ... 86 mm (modules, capacitors): up to ~25 mm is fine (20 mm planned).
  - XT60 edge: the cockpit slopes inward above the board, so the mated plug + solder cups may reach at most
    ~17 mm past the board edge before the cables bend down. Do not move the XT60s further out or make them
    vertical.
  - Board length stays 100 mm along the robot; the 4 x M3 hole positions above are used for the posts.
- The chassis base has no screw posts yet (open item 2 in `3d_design/README.md`); they will be 23.5 mm tall.
- PCBWay charges the same up to 100 x 100 mm, so the board could grow to 100 mm wide **if** the chassis has
  room. The free width at board height is still to be measured (open item 3 in `3d_design/README.md`); the
  inside of the body is exactly 100 mm wall to wall, so a full 100 mm board will **not** fit.
- Check script and drawing: `3d_design/tools/chassis/battery_stack_check.py`,
  `3d_design/chassis/battery_stack_v1.1.png`.

Who does what: the 3D chat decides where the board and battery go and adds the screw posts; the PCB chat
keeps the hole positions above, or tells the 3D chat (by updating this section) if they change.
