"""Emit an OpenSCAD script that rebuilds the same plate (geometry from the routed board)."""
import sys, pickle
from design import *; import gen
OUT=sys.argv[1]
C,PI,r=pickle.load(open(OUT+'/board.pkl','rb')); labels=pickle.load(open(OUT+'/labels.pkl','rb'))
bot,top=gen.segments(r)
L=[]; w=L.append
w('// TarlAI Rover Motherboard v1.0 - 3D-printable single-sided carrier plate')
w('// Generated from the routed netlist. Units: mm. Board origin = bottom-left corner, top face at z = %.1f.'%BT)
w('// Print TOP FACE DOWN (standoffs and wire channels facing up). Pin holes are nominal 1.0 mm; ream if your printer shrinks holes.')
w('$fn = 28;')
w('BOARD = [%.2f, %.2f]; T = %.2f; CORNER_R = %.1f;'%(BW,BH,BT,gen.CORNER_R))
w('CH_W = %.2f; CH_D = %.2f;    // bottom wire channels (22-24 AWG solid core)'%(gen.CH_W,gen.CH_D))
w('JT_W = %.2f; JT_D = %.2f;    // top-side jumper grooves'%(gen.JT_W,gen.JT_D))
w('ENG = %.2f;                  // label engraving depth'%gen.ENG)
w('STAND_H = %.1f; STAND_D = %.1f; M3 = %.1f;'%(gen.STAND_H,gen.STAND_OD,gen.M3))
w('mounts = [%s];'%', '.join('[%.2f,%.2f]'%m for m in MOUNT))
holes=[]
for ref,c in C.items():
    for p,(i,j) in c.pins.items(): holes.append((X(i),Y(j),c.hole,f'{ref}.{p}'))
for n,v in r.vias.items():
    for (i,j) in sorted(v): holes.append((X(i),Y(j),1.0,f'JUMPER {n}'))
w('// [x, y, diameter]  -- every component hole sits on the 2.54 mm grid (x = %.2f + 2.54*i, y = %.2f + 2.54*j)'%(GX0,GY0))
w('holes = [\n  '+',\n  '.join('[%.3f,%.3f,%.2f]  /* %s */'%h for h in holes)+'\n];')
w('// bottom channel segments [x1,y1,x2,y2]  (net in comment)')
w('channels = [\n  '+',\n  '.join('[%.3f,%.3f,%.3f,%.3f] /* %s */'%(a[0],a[1],b[0],b[1],n) for n,a,b in bot)+'\n];')
w('jumpers = [\n  '+',\n  '.join('[%.3f,%.3f,%.3f,%.3f] /* %s */'%(a[0],a[1],b[0],b[1],n) for n,a,b in top)+('\n];' if top else '];'))
w('labels = [\n  '+',\n  '.join('["%s", %.2f, %.2f, %.2f, %d]'%(t,x,y,s,rot) for t,x,y,s,rot in labels)+'\n];')
w('outlines = [\n  '+',\n  '.join('[%.2f,%.2f,%.2f,%.2f] /* %s */'%(*c.body,ref) for ref,c in C.items() if c.body)+'\n];')
w('''
module slot(a, b, wd, z0, h) hull() { translate([a[0],a[1],z0]) cylinder(d=wd, h=h); translate([b[0],b[1],z0]) cylinder(d=wd, h=h); }
module plate() linear_extrude(T) offset(r=CORNER_R) offset(delta=-CORNER_R) square(BOARD);
difference() {
  union() {
    plate();
    for (m = mounts) translate([m[0], m[1], -STAND_H]) cylinder(d=STAND_D, h=STAND_H + 0.01);
  }
  for (h = holes) translate([h[0], h[1], -STAND_H - 1]) cylinder(d=h[2], h=T + STAND_H + 2, $fn=20);
  for (m = mounts) translate([m[0], m[1], -STAND_H - 1]) cylinder(d=M3, h=T + STAND_H + 2);
  for (s = channels) slot([s[0],s[1]], [s[2],s[3]], CH_W, -0.01, CH_D + 0.01);
  for (s = jumpers)  slot([s[0],s[1]], [s[2],s[3]], JT_W, T - JT_D, JT_D + 0.01);
  // top artwork (engraved): part outlines + labels
  for (o = outlines) translate([0,0,T-ENG]) linear_extrude(ENG + 0.01)
    difference() { translate([o[0]-0.3,o[1]-0.3]) square([o[2]-o[0]+0.6, o[3]-o[1]+0.6]); translate([o[0]+0.3,o[1]+0.3]) square([o[2]-o[0]-0.6, o[3]-o[1]-0.6]); }
  for (l = labels) translate([l[1], l[2], T - ENG]) rotate(l[4]) linear_extrude(ENG + 0.01)
    text(l[0], size=l[3]*0.72, font="Liberation Sans:style=Bold", halign="center", valign="center");
}
''')
open(OUT+'/tarlAI_motherboard.scad','w').write('\n'.join(L)); print('scad lines',len(L))
