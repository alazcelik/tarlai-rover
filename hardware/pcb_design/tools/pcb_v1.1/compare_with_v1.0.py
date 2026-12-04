"""Prove that v1.1 only changes silkscreen: every copper, solder-mask, outline and drill file must be identical to
v1.0 once the header comments (file name, date, KiCad version) are ignored. Run from this folder after export.sh."""
import os, zipfile, sys

PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'pcb')
old = zipfile.ZipFile(os.path.join(PCB, 'v1.0', 'fabrication', 'tarlAI_pcb_v1.0_gerbers.zip'))
new = zipfile.ZipFile(os.path.join(PCB, 'v1.1', 'fabrication', 'tarlAI_pcb_v1.1_gerbers.zip'))


def body(z, name):
    """File content without comment lines: G04 (Gerber comment) and ; (Excellon comment)."""
    lines = z.read(name).decode().splitlines()
    return [l for l in lines if not l.startswith(('G04', ';'))]


SAME = ['B_Cu.gbl', 'F_Cu.gtl', 'B_Mask.gbs', 'F_Mask.gts', 'Edge_Cuts.gm1', 'PTH.drl', 'NPTH.drl']
bad = []
for layer in SAME:
    a, b = body(old, 'tarlAI_v1-' + layer), body(new, 'tarlAI_v1.1-' + layer)
    same = a == b
    print(f'{layer:15s} {"identical" if same else "DIFFERENT"}  ({len(b)} lines)')
    if not same:
        bad.append(layer)
for layer in ('F_Silkscreen.gto', 'B_Silkscreen.gbo'):
    print(f'{layer:15s} changed on purpose ({len(old.read("tarlAI_v1-" + layer))} -> {len(new.read("tarlAI_v1.1-" + layer))} bytes)')
print('ONLY SILKSCREEN CHANGED' if not bad else f'PROBLEM: {bad} changed')
sys.exit(1 if bad else 0)
