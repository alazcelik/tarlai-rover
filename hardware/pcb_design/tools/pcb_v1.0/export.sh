set -e
cd /home/claude/work/pcb2
rm -rf gerber && mkdir -p gerber out
kicad-cli pcb export gerbers -o gerber/ -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask --no-x2 --no-netlist --disable-aperture-macros tarlai_routed.kicad_pcb >/dev/null
kicad-cli pcb export drill -o gerber/ --format excellon --excellon-separate-th -u mm tarlai_routed.kicad_pcb >/dev/null
rm -f gerber/*.gbrjob
cd gerber; for f in tarlai_routed-*; do mv "$f" "tarlAI_v1-${f#tarlai_routed-}"; done
rm -f ../out/tarlAI_v1_gerbers.zip; zip -q ../out/tarlAI_v1_gerbers.zip *
S=/tmp/claude-0/-home-claude/031fca3c-0e4a-5cac-adc0-dbfa16c31dd7/scratchpad
for side in F B; do cu=$([ $side = F ] && echo gtl || echo gbl); sk=$([ $side = F ] && echo gto || echo gbo); mk=$([ $side = F ] && echo gts || echo gbs)
gerbv -x png -D 400 -B 0.03 -o $S/real_$side.png -b '#155c35' -f '#111111ff' tarlAI_v1-NPTH.drl -f '#111111ff' tarlAI_v1-PTH.drl -f '#f2f2f2ff' tarlAI_v1-${side}_Silkscreen.$sk -f '#d9b45aff' tarlAI_v1-${side}_Mask.$mk -f '#1f7a46ff' tarlAI_v1-${side}_Cu.$cu -f '#0b3d22ff' tarlAI_v1-Edge_Cuts.gm1 2>/dev/null; done
