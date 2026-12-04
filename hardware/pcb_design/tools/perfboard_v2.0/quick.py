import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, json, sys
exec(open('route3.py').read())
order=json.loads(sys.argv[1]); print(build(order))
fig,ax=plt.subplots(figsize=(9,10))
for c in range(1,NC+1):
    for r in range(1,NR+1): ax.plot(c,r,'o',ms=3,mfc='white',mec='#aaa')
cmap=plt.get_cmap('tab20')
nets=list(NETS)
for x in W:
    xs=[p[0] for p in x['pts']]; ys=[p[1] for p in x['pts']]
    col='k' if x['net']=='GND' else cmap(nets.index(x['net'])%20)
    ax.plot(xs,ys,'-',color=col,lw=3 if x['kind'] in('pwr','bus') else 1.8)
    ax.text(xs[len(xs)//2],ys[len(ys)//2],x['net'],fontsize=5)
for xy,(p,pn) in ALLPINS.items(): ax.plot(*xy,'s',ms=5,color='r' if xy in PIN_NET else '#999')
for p,d in PARTS.items():
    if d['box']: x0,y0,x1,y1=d['box']; ax.add_patch(plt.Rectangle((x0,y0),x1-x0,y1-y0,fill=False,ec='b',lw=0.6))
ax.set_xticks(range(1,27)); ax.set_xticklabels(list(COLS)); ax.set_yticks(range(1,31)); ax.invert_yaxis(); ax.set_aspect('equal'); ax.grid(alpha=0.2)
fig.savefig('/tmp/claude-0/-home-claude/031fca3c-0e4a-5cac-adc0-dbfa16c31dd7/scratchpad/q.png',dpi=110,bbox_inches='tight')
