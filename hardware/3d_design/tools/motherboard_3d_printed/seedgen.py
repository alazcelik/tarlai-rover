import sys,random
from place import *
random.seed(int(sys.argv[2]))
pl=eval(open(sys.argv[1]).read().split('\n#')[0])
keys=[k for k in pl if not k.startswith('_')]
def bad(p):
    ok,why=valid(make(p)); return None if ok else why
for attempt in range(20000):
    w=bad(pl)
    if w is None: break
    ref=[k for k in keys if w.endswith(k) or (' '+k+' ') in (' '+w+' ')]
    ref=random.choice(ref) if ref else random.choice(keys)
    if ref.startswith('TB') and random.random()<0.8:
        side=random.choice(['L','R','B','T'])
        if side=='L': i,j,r=2,random.randint(3,22),random.choice([1,3])
        elif side=='R': i,j,r=31,random.randint(3,22),random.choice([1,3])
        elif side=='B': i,j,r=random.randint(3,30),2,random.choice([0,2])
        else: i,j,r=random.randint(3,30),23,random.choice([0,2])
    else:
        i,j,r=pl[ref]; i+=random.randint(-4,4); j+=random.randint(-4,4); r=random.randrange(4) if random.random()<0.3 else r
    pl[ref]=(i,j,r)
print(attempt,bad(pl)); open(sys.argv[3],'w').write(repr(pl))
