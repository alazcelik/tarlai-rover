#!/bin/bash
# Gerbers + drill files for PCB v1.1, with the same settings as v1.0 (no X2, no aperture macros: maximum fab
# compatibility). Run from this folder after add_logos.py. Needs kicad-cli (KiCad 7) and zip.
set -e
cd "$(dirname "$0")/../../pcb/v1.1"
BOARD=kicad/tarlAI_pcb_v1.1.kicad_pcb
G=fabrication/gerber
rm -rf $G && mkdir -p $G
kicad-cli pcb export gerbers -o $G/ -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask \
  --no-x2 --no-netlist --disable-aperture-macros $BOARD >/dev/null
kicad-cli pcb export drill -o $G/ --format excellon --excellon-separate-th -u mm $BOARD >/dev/null
rm -f $G/*.gbrjob
cd $G
for f in tarlAI_pcb_v1.1-*; do mv "$f" "tarlAI_v1.1-${f#tarlAI_pcb_v1.1-}"; done
rm -f ../tarlAI_pcb_v1.1_gerbers.zip
zip -q ../tarlAI_pcb_v1.1_gerbers.zip *
cd .. && rm -rf gerber
unzip -l tarlAI_pcb_v1.1_gerbers.zip
