import math
exec(open('render.py').read())
from matplotlib.patches import FancyArrowPatch
# ---------- 4. power + signal block diagram ----------
def box(ax,x,y,w,h,t,fc,fs=8.5):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.08',fc=fc,ec='#333',lw=1.2)); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs,weight='bold')
def arr(ax,a,b,c,t='',lw=2.4,ls='-'):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=14,color=c,lw=lw,ls=ls))
    if t: ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+0.13,t,ha='center',fontsize=7.2,color=c,weight='bold')
def p_power(ax):
    ax.set_xlim(0,12); ax.set_ylim(0,8.6); ax.axis('off'); ax.set_title('4. POWER & SIGNAL OVERVIEW',fontsize=13,weight='bold',loc='left')
    box(ax,0.2,3.9,1.6,1.0,'2S 18650\n7.4 V\n(6.0-8.4 V)','#ffd6d6'); box(ax,2.2,3.95,1.2,0.9,'SWITCH\n(+ 5 A fuse\nrecommended)','#eeeeee',7.5)
    arr(ax,(1.8,4.4),(2.2,4.4),COL['BAT+'])
    box(ax,3.9,3.95,1.3,0.9,'BAT+  A26\nBAT-  B26','#ffd6d6',8)
    arr(ax,(3.4,4.4),(3.9,4.4),COL['BAT+'])
    box(ax,6.0,6.6,1.9,0.9,'MP1584 #2\n5 V for the Pi','#ffe0c0'); box(ax,6.0,4.0,1.9,0.9,'MP1584 #1\n5 V for servos','#f6d0e6'); box(ax,6.0,1.4,1.9,0.9,'TB6612FNG\nVM (straight\nfrom battery)','#f4c6c6',8)
    for y in (7.05,4.45,1.85): arr(ax,(5.2,4.4),(6.0,y),COL['BAT+'],lw=2.2)
    box(ax,8.8,6.6,1.8,0.9,'Pi Zero\nJ1 pins 2 + 4','#fff4c2'); arr(ax,(7.9,7.05),(8.8,7.05),COL['5V_PI'],'5 V')
    box(ax,8.8,4.0,1.8,0.9,'3 servos  + pin\n(+ C2 470 uF)','#d8f0d0',8); arr(ax,(7.9,4.45),(8.8,4.45),COL['5V_SERVO'],'5 V')
    box(ax,8.8,1.4,1.8,0.9,'2 TT motors\n(capped 70 % PWM)','#e6e6e6',8); arr(ax,(7.9,1.85),(8.8,1.85),'#555','AO / BO')
    box(ax,8.8,5.3,1.8,0.85,'ADS1115 VDD\nTB6612 VCC STBY\nPWMA PWMB','#cfe3f7',7.2); arr(ax,(9.7,6.6),(9.7,6.15),COL['3V3']); ax.text(10.75,6.35,'3.3 V from\nJ1 pins 1, 17',fontsize=7.2,color=COL['3V3'],weight='bold',va='center')
    box(ax,0.2,0.4,4.6,2.6,'',"#ffffff")
    ax.text(0.35,2.85,'Pi Zero pin assignments',fontsize=9,weight='bold',va='top')
    rows=[('GPIO23 / pin 16','TB6612 AIN1  (left motor)'),('GPIO24 / pin 18','TB6612 AIN2  (left motor)'),('GPIO27 / pin 13','TB6612 BIN1  (right motor)'),
          ('GPIO22 / pin 15','TB6612 BIN2  (right motor)'),('GPIO12 / pin 32','Servo 1  pan'),('GPIO13 / pin 33','Servo 2  tilt'),('GPIO18 / pin 12','Servo 3'),
          ('GPIO2 / pin 3, GPIO3 / pin 5','ADS1115 SDA, SCL  (address 0x48)'),('GPIO17 / pin 11','Soil sensor power (on only while reading)'),('ADS1115 A0','Soil sensor AO')]
    for i,(a,b) in enumerate(rows): ax.text(0.35,2.5-i*0.205,a,fontsize=7.3,family='monospace'); ax.text(2.35,2.5-i*0.205,b,fontsize=7.3)
    ax.text(5.2,0.75,'All grounds meet on the GND bus (row 26 bare wire).\nBattery -, both MP1584 grounds, TB6612, servos, ADS1115, soil sensor and the Pi (J1 pins 6, 14, 20, 30, 34).',fontsize=7.6,va='center')
# ---------- 5. wire list ----------
pinname={}
for p,d in PARTS.items():
    for pn,xy in d['pins'].items(): pinname[xy]=f"{p}.{pn}".replace('GND1','GND').replace('GND2','GND').replace('GND3','GND')
def hole(pt): 
    return name(int(pt[0]),int(pt[1])) if float(pt[0]).is_integer() and float(pt[1]).is_integer() else None
rows=[]
for x in W:
    L=sum(math.dist(a,b) for a,b in zip(x['pts'],x['pts'][1:]))*2.54
    via=[hole(p) for p in x['pts'][1:-1] if hole(p)]
    kind={'bus':'BARE tinned','pwr':'insulated, thick','link':'short leg / solder bridge','sig':'insulated'}[x['kind']]
    rows.append([str(x['id']),x['net'],hole(x['pts'][0]),x['frm'],hole(x['pts'][-1]),x['to'],', '.join(via) if (x['kind'] in('pwr','bus') or x['net'] in('GND','3V3','5V_PI','5V_SERVO')) and via else 'any route',kind,f"{L+10:.0f}" if x['kind']!='link' else '-'])
def p_list(ax,chunk,title):
    ax.axis('off'); ax.set_title(title,fontsize=12,weight='bold',loc='left')
    t=ax.table(cellText=chunk,colLabels=['#','Net','From','(part)','To','(part)','Route via','Wire','Cut mm'],loc='upper left',cellLoc='left',
               colWidths=[0.03,0.08,0.045,0.2,0.045,0.22,0.15,0.12,0.05])
    t.auto_set_font_size(False); t.set_fontsize(6.6); t.scale(1,1.32)
    for (r,c),cell in t.get_celld().items():
        cell.set_linewidth(0.3)
        if r==0: cell.set_facecolor('#333'); cell.get_text().set_color('white'); cell.get_text().set_weight('bold')
        elif c==1:
            n=chunk[r-1][1]; cell.get_text().set_color(COL.get(n,'k')); cell.get_text().set_weight('bold')
# ---------- 6. build notes ----------
NOTES="""BEFORE YOU SOLDER
1. Cut the board: score both faces along hole row 27 with a sharp knife (several passes), snap over a table edge, sand smooth. Keep rows 1-26.
2. Check every module's printed labels against this sheet:
   - TB6612FNG row A (row 16, C-J): PWMA AIN2 AIN1 STBY BIN1 BIN2 PWMB GND.  Row B (row 22): VM VCC GND AO1 AO2 BO2 BO1 GND.  PWMA must sit opposite VM.
   - Its two pin rows are drawn 6 holes apart (15.24 mm). If yours are 7 apart, put row B on row 23 - every wire still lands on the same pins.
   - ADS1115: VDD GND SCL SDA ADDR ALRT A0 A1 A2 A3.   Soil module: VCC GND DO AO.   MP1584: IN+ IN- OUT+ OUT-.
3. Test-fit the Pi before soldering J1: Pi Zero FACE-DOWN (chips toward the board), SD-card end over column V. Its pin 1 lands on V3. Take it out of the case.
ORDER OF WORK
4. Solder the low parts first: the two bare GND buses (row 26 B-X and row 1 F-T), the wire links, the battery and motor wires last.
5. MP1584s lie flat UNDER the Pi on a strip of electrical tape. Solder short legs (cut resistor legs or solid wire) from each pad to its marked hole.
   Solder a leg on all 4 pads to hold it down; only the marked ones carry a wire (IN- and OUT- are joined inside the module).
   If your MP1584s are adjustable, set both to 5.0 V with a multimeter before connecting anything. Nothing under the Pi outline may be taller than about 9 mm.
6. Solder the female headers (J1 2x20, TB6612 2x8, ADS1115 1x10) and the male headers (3 servo 1x3, soil 1x4). Plug the modules in to align the strips while soldering.
7. Wires 1-27 are power and ground, 28-32 are 3.3 V, 33-47 are signals and motor outputs. Signal wires may take any route underneath: insulated wires can cross. Keep battery and 5 V
   wires on the left/bottom, logic wires on the right, as drawn.
8. Bridge J1 pins 2 and 4 (holes V2 and U2, both 5 V). C1 and C2: the stripe on the can is minus.
TEST BEFORE PLUGGING IN THE PI
9. Nothing plugged in, battery off: beep-test BAT+ (A26) to GND (B26) - must NOT beep. Same for 5 V (V2) and the servo rail (L24) to GND.
10. Battery on, still no Pi or modules: V2 reads 5.0 V, L24 reads 5.0 V, VM (C22) reads the battery voltage. Switch off.
11. Plug in the TB6612 and ADS1115, then the Pi. Power on: `i2cdetect -y 1` shows 0x48.
SOFTWARE
12. Motors: gpiozero Motor(23, 24) left, Motor(27, 22) right, scale every speed by 0.70 (TT motors are 6 V, the pack is up to 8.4 V).
13. Servos: pigpio set_servo_pulsewidth on GPIO 12, 13, 18 (500-2500 us).  Soil: set GPIO17 high, wait 50 ms, read ADS1115 A0, set GPIO17 low
    - powering the resistive probe only while reading stops it corroding.
FITTING IN THE CHASSIS
14. The cut board is about 7.0 x 7.1 cm; it sits on the floor behind the battery holder, cut edge (motor/battery wires) toward the front.
    Two of the original corner holes are on the J1 edge; drill two 3 mm holes in the cut corners and send me the hole spacing so I can put matching holes in the base."""
def p_notes(ax):
    ax.axis('off'); ax.set_title('6. BUILD NOTES',fontsize=13,weight='bold',loc='left')
    ax.text(0.0,0.98,NOTES,fontsize=7.9,va='top',family='DejaVu Sans',linespacing=1.45,transform=ax.transAxes)
page('4_power_overview.png',p_power,legend_on=False)
half=(len(rows)+1)//2
page('5a_wire_list.png',lambda ax:p_list(ax,rows[:half],f'5. WIRE LIST (1/2) - {len(rows)} wires'),legend_on=False)
page('5b_wire_list.png',lambda ax:p_list(ax,rows[half:],'5. WIRE LIST (2/2)'),legend_on=False)
page('6_build_notes.png',p_notes,legend_on=False)
pdf.close()
import csv
with open('tarlAI_perfboard_wire_list.csv','w',newline='') as f:
    w_=csv.writer(f); w_.writerow(['#','net','from hole','from','to hole','to','route via','wire','cut length mm']); w_.writerows(rows)
print('pages done',len(rows))
