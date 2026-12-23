import re,sys,itertools
from pathlib import Path
def compare(log,target,phase):
    views={}
    for line in log.splitlines():
        if f'tcp127 target={target} ' not in line: continue
        row=dict(re.findall(r'(\w+)=(\S+)',line))
        k=(row['phase'],int(row['se']),int(row['sa']),int(row['inst']))
        assert k not in views
        views[k]={f:tuple(int(x,0) for x in row[f].split(',')) for f in ('tcp','l0','credit','cntl','l0cfg','gl1c','gcrd_disable','inv_disable')}
        assert len(views[k]['l0cfg'])==2
        assert not all(x==0xffffffff for v in views[k].values() for x in v)
    assert set(views)==set(itertools.product(('pre',phase),range(2),range(2),range(2)))
    for k,b in views.items():
        if k[0]!=phase: continue
        a=views[('pre',*k[1:])]
        delta={f:(a[f],b[f]) for f in a if a[f]!=b[f]}
        if delta:print('SE SA instance',k[1:],delta)
    print('Verified eight paired TCP views',target,phase)
if __name__=='__main__':compare(Path(sys.argv[1]).read_text(),int(sys.argv[2]),sys.argv[3])
