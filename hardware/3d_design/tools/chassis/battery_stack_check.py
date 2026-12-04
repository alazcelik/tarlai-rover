"""Open item 1: where the 2 x 18650 holder goes so the 70 x 100 mm PCB fits (chassis v1.1).

Decision checked here: the battery holder lies flat on the floor, the PCB sits ABOVE it on 4 screw posts,
the board's long side runs along the robot, XT60 edge toward the front cockpit, Pi end toward the rear door.

The script places simple boxes (battery holder, posts, PCB, part envelopes, XT60 plugs + cables) in the
chassis v1.1 assembly frame and checks them against every chassis part. It prints the overlap volume
(must be 0) and the smallest gaps, and draws a side view and a top view.

Frame (same as the other chassis scripts): x = width, y = up, z = length, cockpit (front) at -z.
Run from this folder:  python3 battery_stack_check.py [out.png]
Needs: trimesh, manifold3d, shapely, networkx, matplotlib.
"""
import sys, os
import numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import asm, sec
from m64 import toM

HERE = os.path.dirname(os.path.abspath(__file__))
CH = os.path.join(HERE, '../../chassis/v1.1_pantilt_roof/')

# ---------------- chassis numbers (measured from the v1.1 STLs) ----------------
FLOOR = 16.72          # top of the base plate
CX = 42.0              # chassis centre line in x

# ---------------- decision parameters ----------------
# Battery holder: plain 2 x 18650 side-by-side holder. Typical size 77 x 41 x 21 mm; we reserve a box with margin.
HOLD_L, HOLD_W, HOLD_H = 80.0, 42.0, 21.0   # height is the critical number: must be <= 21
HOLD_Z0 = -20.0                 # front end of the holder; rear end at -20 + 80 = 60 (next to the rear door)
POST_H = 23.5                   # PCB screw-post height above the floor -> PCB underside at y = 40.22
SOLDER = 1.5                    # solder joints / leads clipped short under the PCB
PCB_T = 1.6
BOARD_FRONT_Z = -40.0           # z of the PCB's XT60 edge (board v = 100); Pi edge (v = 0) at z = 60.0
BOARD_X0 = CX - 35.0            # board spans x 7 ... 77
# Part heights above the PCB top (from hardware/README.md "Shared interface" and the KiCad layout)
H_PI = 13.5     # Pi Zero face-down: 8.5 mm female header + 2.5 mm Pi header plastic (= the 11 mm standoffs)
                #   + 1.4 mm Pi PCB + ~0.6 mm for the (almost flat) back side
H_MID = 20.0    # modules on female headers, 470 uF caps (tallest parts)
H_XT60 = 10.0   # XT60PW right-angle sockets
PLUG_L = 17.5   # XT60 overhang + mated plug body + solder cups, measured out from the board edge
PLUG_H = 9.5    # top of the plug above the PCB top
DROP_T = 10.0   # after the plug the cables bend DOWN into the empty front floor bay (in front of the holder)

PCB_Y0 = FLOOR + POST_H
PCB_Y1 = PCB_Y0 + PCB_T


def board_to_chassis(u, v):
    """Board coordinates (mm from top-left, parts side up, Pi end at v=0) -> chassis (x, z).
    Seen from above with the robot's front at the bottom of the board drawing, board u runs toward -x."""
    return BOARD_X0 + 70.0 - u, BOARD_FRONT_Z + 100.0 - v


def cbox(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def board_box(u0, u1, v0, v1, y0, y1):
    xa, za = board_to_chassis(u0, v0); xb, zb = board_to_chassis(u1, v1)
    return cbox(min(xa, xb), max(xa, xb), y0, y1, min(za, zb), max(za, zb))


def build_items():
    it = {}
    hx0 = CX - HOLD_W / 2
    it['battery holder'] = cbox(hx0, hx0 + HOLD_W, FLOOR, FLOOR + HOLD_H, HOLD_Z0, HOLD_Z0 + HOLD_L)
    posts = []
    for u, v in [(3.5, 34), (66.5, 34), (3.5, 96.5), (66.5, 96.5)]:
        x, z = board_to_chassis(u, v)
        c = trimesh.creation.cylinder(radius=3.5, height=POST_H, sections=32)   # 7 mm post foot
        c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        c.apply_translation([x, FLOOR + POST_H / 2, z]); posts.append(c)
    it['screw posts'] = trimesh.util.concatenate(posts)
    it['PCB + solder side'] = board_box(0, 70, 0, 100, PCB_Y0 - SOLDER, PCB_Y1)
    it['Pi Zero stack'] = board_box(1, 69, 0.5, 31, PCB_Y1, PCB_Y1 + H_PI)
    it['modules + caps'] = board_box(0, 70, 31, 86, PCB_Y1, PCB_Y1 + H_MID)
    it['XT60 sockets'] = board_box(0, 70, 86, 101.5, PCB_Y1, PCB_Y1 + H_XT60)
    it['XT60 plugs'] = board_box(2, 58, 100, 100 + PLUG_L, PCB_Y1 - 1, PCB_Y1 + PLUG_H)
    it['cables down to floor'] = board_box(2, 58, 100 + PLUG_L - DROP_T - 2, 100 + PLUG_L - 2, FLOOR + 1, PCB_Y1 - 1)  # bends back a little
    # battery swap: holder slides out backward once the rear door is off
    it['(holder slide-out path)'] = cbox(hx0, hx0 + HOLD_W, FLOOR + 0.3, FLOOR + HOLD_H, HOLD_Z0, 80)
    return it


def load_chassis():
    p = {'base': asm.base_to_asm(trimesh.load(CH + 'tarlAI_base.stl'))}
    for k, f in [('roof', 'tarlAI_Roof_pantilt.stl'), ('cockpit', 'tarlAI_Front_Cockpit.stl'),
                 ('rear door', 'tarlAI_Rear_door.stl'), ('left wall', 'tarlAI_Wall_Left.stl'),
                 ('right wall', 'tarlAI_Wall_Right.stl')]:
        p[k] = trimesh.load(CH + f)
    return p


def main(out_png):
    ch = load_chassis(); items = build_items()
    print(f'PCB underside y={PCB_Y0:.2f}, top y={PCB_Y1:.2f}; board z {BOARD_FRONT_Z:.1f} .. {BOARD_FRONT_Z+100:.1f}, '
          f'x {BOARD_X0:.1f} .. {BOARD_X0+70:.1f}')
    print(f'battery holder top y={FLOOR+HOLD_H:.2f} -> gap to solder side '
          f'{PCB_Y0-SOLDER-(FLOOR+HOLD_H):.2f} mm')
    bad = 0
    pq = {k: trimesh.proximity.ProximityQuery(m) for k, m in ch.items()}
    for name, m in items.items():
        for k, c in ch.items():
            if name.startswith('(') and k == 'rear door':
                continue    # the door is removed for a battery swap
            if name == 'screw posts' and k == 'base':
                continue    # the posts will be fused to the base (open item 2)
            v = (toM(m) ^ toM(c)).volume()
            if v > 1e-3:
                print(f'  OVERLAP {name} x {k}: {v:.1f} mm^3'); bad += 1
        # smallest gap to any chassis part: sample points on the item's surface
        pts = m.sample(4000, return_index=False) if not name.startswith('(') else m.vertices
        gaps = {}
        for k in ch:
            if (name == 'screw posts' and k == 'base') or (name.startswith('(') and k == 'rear door'):
                continue
            d = np.abs(pq[k].signed_distance(pts)).min()
            gaps[k] = d
        k = min(gaps, key=gaps.get)
        print(f'  {name:24s} nearest chassis part: {k:10s} {gaps[k]:5.1f} mm')
    print('RESULT:', 'no overlaps' if bad == 0 else f'{bad} overlaps')
    draw(ch, items, out_png)
    return bad


def draw(ch, items, out_png):
    fig, axs = plt.subplots(1, 2, figsize=(17, 7.5))
    cols = {'battery holder': '#d9822b', 'screw posts': '#555', 'PCB + solder side': '#2e7d32',
            'Pi Zero stack': '#c62828', 'modules + caps': '#1565c0', 'XT60 sockets': '#f9a825',
            'XT60 plugs': '#fbc02d', 'cables down to floor': '#8d6e63'}
    # side view: chassis section at the centre line x = 42 and at a roof-post line x = 24.5
    ax = axs[0]
    for xs, ls in [(CX, '-'), (24.5, ':')]:
        for k, m in ch.items():
            for p in sec.section_polys(m, 0, xs):
                x, y = p.exterior.xy   # (y, z) pairs -> draw z horizontally
                ax.fill(y, x, color='#bbb' if ls == '-' else 'none', ec='#666', ls=ls, lw=0.8)
    for name, m in items.items():
        if name.startswith('('):
            continue
        for i, part in enumerate(m.split() if name == 'screw posts' else [m]):
            (x0, y0, z0), (x1, y1, z1) = part.bounds
            ax.add_patch(Rectangle((z0, y0), z1 - z0, y1 - y0, fc=cols[name], ec='k', alpha=0.6,
                                   label=name if i == 0 else None))
    ax.set_aspect('equal'); ax.set_xlabel('z (mm)   front / cockpit  <---   --->  rear door'); ax.set_ylabel('y (mm)')
    ax.set_title('Side view, section at chassis centre (grey) and at roof-tab line x=24.5 (dotted)')
    ax.legend(loc='upper left', fontsize=8); ax.set_xlim(-72, 75); ax.set_ylim(10, 85)
    # top view: floor outline + items
    ax = axs[1]
    for p in sec.section_polys(ch['base'], 1, 15.2):
        ax.fill(*p.exterior.xy, color='#ddd', ec='#666')
        for h in p.interiors:
            ax.fill(*h.xy, color='w', ec='#666')
    for name, m in items.items():
        if name.startswith('('):
            continue
        (x0, y0, z0), (x1, y1, z1) = m.bounds
        if name == 'screw posts':
            for c in m.split():
                (a, _, b), (c2, _, d) = c.bounds
                ax.add_patch(plt.Circle(((a + c2) / 2, (b + d) / 2), 3.5, color=cols[name]))
            continue
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=cols[name], ec='k', alpha=0.35))
        ax.text((x0 + x1) / 2, (z0 + z1) / 2, name, ha='center', va='center', fontsize=7)
    ax.set_aspect('equal'); ax.set_xlabel('x (mm)'); ax.set_ylabel('z (mm)  (front = bottom)')
    ax.set_title('Top view on the base plate'); ax.set_xlim(-12, 96); ax.set_ylim(-68, 70)
    plt.tight_layout(); plt.savefig(out_png, dpi=90)
    print('wrote', out_png)


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1] if len(sys.argv) > 1 else 'battery_stack_check.png') else 0)
