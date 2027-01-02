import sys,re,ast,subprocess
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent))
import diagnostics as d
def pattern(p):
    tree=ast.parse((P(__file__).resolve().parent/p).read_text())
    if p=='guard.py':
        return re.compile(next(node.value for node in ast.walk(tree) if isinstance(node,ast.Constant) and str(node.value).startswith('(?i)btrfs')))
    expr=next(x.value.args[0] for x in tree.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id',None)=='bad')
    def string(n):
        if isinstance(n,ast.Constant):return n.value
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add):return string(n.left)+string(n.right)
        assert isinstance(n,ast.Attribute) and n.attr=='EXTRA'
        return d.EXTRA
    return re.compile(string(expr),re.I)
s='v=1 gfx=7,1,1,0,1,0 compute=15,1000,2500,0,999,0'
d.validate(s)
for broken in [s+'x','-',s[:-1]+'1',s.replace('gfx=7','gfx=3'),s.replace('compute=15','compute=16'),s.replace('1000',str(2**64))]:
    try:d.validate(broken)
    except ValueError:continue
    raise AssertionError(broken)
cases=['ring comp_1.0.0 timeout, signaled seq=22, emitted seq=23','ring gfx_0.0.0 timed out','Fence fallback timer expired on ring gfx_0.0.0','native213 unrecovered scheduler timeout on comp_1.0.0','native212 capped wait without ring progress','native wait reached 5s limit','GPU reset','BTRFS error','GPU recovery failed','page fault','amdgpu: *ERROR*','VM_L2_PROTECTION_FAULT_STATUS: 0x0001']
for p in ['watch.py','guard.py']:
    pat=pattern(p)
    assert all(pat.search(x) for x in cases)
    assert not pat.search('amdgpu: native178 unsupported info=0x21')
    assert not pat.search('amdgpu: 4700S CP debug: enabled') and pat.search('amdgpu: BUG: test')
    for b in [-1,-2,-3,-4,-5]:
        rows=subprocess.check_output(['journalctl','-k','-b',str(b),'-o','cat','--no-pager'],text=True).splitlines()
        start=next(i for i,x in enumerate(rows) if "native177 ready" in x)
        rows=rows[start:]
        hits=[x for x in rows if pat.search(x)]
        print(p,b,len(rows),len(hits),[x[:105] for x in hits[:2]])
print('PASS decoder, invalid inputs and warning fixtures')
