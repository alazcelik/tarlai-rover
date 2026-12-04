import json
p='tarlai.kicad_pro'; d=json.load(open(p))
base=d['net_settings']['classes'][0]
base.update(track_width=0.3,clearance=0.25,via_diameter=0.8,via_drill=0.4)
def cls(name,tw,cl,vd,vdr):
    c=dict(base); c.update(name=name,track_width=tw,clearance=cl,via_diameter=vd,via_drill=vdr); return c
d['net_settings']['classes']=[base,cls('HighCurrent',1.5,0.3,1.4,0.7),cls('Power',1.0,0.3,1.2,0.6),cls('Motor',1.2,0.3,1.2,0.6),cls('Ground',0.8,0.3,1.0,0.5)]
d['net_settings']['netclass_patterns']=[{'netclass':'HighCurrent','pattern':'BAT+'},{'netclass':'Ground','pattern':'GND'},
   {'netclass':'Motor','pattern':'MOT_*'},{'netclass':'Power','pattern':'5V_*'},{'netclass':'Power','pattern':'3V3'}]
r=d['board']['design_settings']['rules']; r.update(min_clearance=0.2,min_track_width=0.2,min_copper_edge_clearance=0.5,min_silk_clearance=0.0,min_resolved_spokes=1)
json.dump(d,open(p,'w'),indent=2)
