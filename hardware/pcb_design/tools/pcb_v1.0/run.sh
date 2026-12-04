set -e
cd /home/claude/work/pcb2
/usr/bin/python3 fpgen.py >/dev/null
/usr/bin/python3 build.py
python3 netclass.py
/usr/bin/python3 -c "
import pcbnew
b=pcbnew.LoadBoard('tarlai.kicad_pcb'); pcbnew.ExportSpecctraDSN(b,'tarlai.dsn')"
timeout 1500 xvfb-run -a java -jar freerouting.jar -de tarlai.dsn -do tarlai.ses -mp ${PASSES:-60} -da > fr.log 2>&1 || true
grep -i "completed\|only" fr.log | head -3
cp tarlai.kicad_pro tarlai_routed.kicad_pro
/usr/bin/python3 finish.py > /dev/null
grep -o "^\[[a-z_]*\]" drc.rpt | sort | uniq -c; grep "Found" drc.rpt
