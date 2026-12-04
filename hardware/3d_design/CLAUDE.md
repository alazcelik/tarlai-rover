# 3D design chat - scope

This chat works on the printed parts of the tarlAI rover: the chassis body and anything else that is 3D-printed.

- Read `hardware/3d_design/README.md` first (versions, open items), then `hardware/README.md` -> "Shared interface".
- Work only inside `hardware/3d_design/`. Do not edit `hardware/pcb_design/`, `rover/` or `desktop/`; another
  chat owns the PCB.
- The one shared file is `hardware/README.md`. When a 3D decision affects the board (battery position, free floor
  area, screw posts), update its "Shared interface" section in the same commit.
- Never overwrite a released version. A change to the chassis goes in a new folder (`chassis/v1.2_<what changed>/`),
  and the version table in `3d_design/README.md` marks which one is current.
- Every STL must be a closed (watertight) mesh in millimetres; check it before committing.
- Keep the generator script for every new file in `tools/`.
