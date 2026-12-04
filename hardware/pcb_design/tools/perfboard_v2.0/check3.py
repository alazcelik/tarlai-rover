from final_route import *
prob=[]
uses={}; edges={}
for x in W:
    full=expand(x['pts'])
    for i,v in enumerate(full):
        if v in ALLPINS and PIN_NET.get(v)!=x['net']: prob.append(f"wire {x['id']} {x['net']} runs over {ALLPINS[v]} at {name(*v)}")
        if 0<i<len(full)-1 and v in ALLPINS: prob.append(f"wire {x['id']} passes through pin {name(*v)} (must only touch its two ends)")
        if i in(0,len(full)-1): m='X'
        else:
            a,b=full[i-1],full[i+1]; m='H' if a[1]==b[1] else ('V' if a[0]==b[0] else 'X')
        uses.setdefault(v,[]).append((x['net'],m,x['id']))
    for a,b in zip(full,full[1:]):
        e=frozenset((a,b))
        if e in edges: prob.append(f"wires {edges[e]} and {x['id']} overlap at {name(*a)}-{name(*b)}")
        edges[e]=x['id']
    for e in (full[0],full[-1]):
        if e not in ALLPINS: prob.append(f"wire {x['id']} ({x['net']}) ends at empty hole {name(*e)}")
cross=0
for v,l in uses.items():
    nets={n for n,m,i in l}
    if len(nets)>1:
        cross+=1
        if len(l)!=2 or any(m=='X' for n,m,i in l) or l[0][1]==l[1][1]: prob.append(f"bad crossing at {name(*v)}: {l}")
# connectivity (union-find over holes, wires connect every hole they touch; crossings of different nets are insulated)
par={}
def f(a):
    par.setdefault(a,a)
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def u(a,b): par[f(a)]=f(b)
for x in W:
    full=expand(x['pts'])
    for a,b in zip(full,full[1:]): u((x['net'],a),(x['net'],b))
# a hole used by the same net twice is a solder joint
for v,l in uses.items():
    for n1,m1,i1 in l:
        for n2,m2,i2 in l:
            if n1==n2: u((n1,v),(n2,v))
for (p1,n1),(p2,n2) in INTERNAL: u(('GND',PARTS[p1]['pins'][n1]),('GND',PARTS[p2]['pins'][n2]))   # joined on the module itself
for net,lst in NETS.items():
    roots={}
    for p,pn in lst:
        xy=PARTS[p]['pins'][pn]
        if (net,xy) not in par and not any((p,pn) in pair for pair in INTERNAL): prob.append(f'{net}: {p}.{pn} not wired'); continue
        roots.setdefault(f((net,xy)),[]).append(f'{p}.{pn}')
    if len(roots)>1: prob.append(f'{net} split: {list(roots.values())}')
# no unconnected-function pin touched
for p,pn in NC_PINS:
    if PARTS[p]['pins'][pn] in uses: prob.append(f'{p}.{pn} should be unconnected')
ends={}
for x in W:
    for e in (x['pts'][0],x['pts'][-1]): ends[e]=ends.get(e,0)+1
print('max wire ends on one pin:',max(ends.values()), [name(*k) for k,v in ends.items() if v>=3])
print('\n'.join(prob) if prob else f'netlist OK: {len(W)} wires, every pin of every net connected, nothing runs over a foreign pin, {cross} insulated crossings')
