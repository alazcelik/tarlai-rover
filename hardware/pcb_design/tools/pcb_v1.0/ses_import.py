import re, pcbnew
def parse(s):
    tok=re.findall(r'\(|\)|"[^"]*"|[^\s()]+',s); st=[[]]
    for t in tok:
        if t=='(': st.append([])
        elif t==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(t.strip('"'))
    return st[0][0]
def find(node,key):
    if isinstance(node,list):
        if node and node[0]==key: yield node
        for c in node: yield from find(c,key)
def import_ses(board,fn):
    tree=parse(open(fn).read())
    res=next(find(tree,'resolution')); div={'um':1000.0,'mil':1/0.0254}[res[1]]*float(res[2])  # units per mm
    mm=lambda v: pcbnew.FromMM(float(v)/div)
    layers={'F.Cu':pcbnew.F_Cu,'B.Cu':pcbnew.B_Cu}
    nt=nv=0
    for netnode in find(next(find(tree,'network_out')),'net'):
        net=board.FindNet(netnode[1])
        for w in find(netnode,'path'):
            lay=layers[w[1]]; width=mm(w[2]); pts=w[3:]
            xy=[(mm(pts[i]),-mm(pts[i+1])) for i in range(0,len(pts),2)]
            for (x1,y1),(x2,y2) in zip(xy,xy[1:]):
                t=pcbnew.PCB_TRACK(board); t.SetStart(pcbnew.VECTOR2I(x1,y1)); t.SetEnd(pcbnew.VECTOR2I(x2,y2))
                t.SetWidth(width); t.SetLayer(lay); t.SetNet(net); board.Add(t); nt+=1
        for v in find(netnode,'via'):
            m=re.search(r'_(\d+):(\d+)_um',v[1]); d,dr=int(m.group(1)),int(m.group(2))
            via=pcbnew.PCB_VIA(board); via.SetPosition(pcbnew.VECTOR2I(mm(v[2]),-mm(v[3])))
            via.SetWidth(pcbnew.FromMM(d/1000)); via.SetDrill(pcbnew.FromMM(dr/1000)); via.SetLayerPair(pcbnew.F_Cu,pcbnew.B_Cu); via.SetNet(net); board.Add(via); nv+=1
    return nt,nv
