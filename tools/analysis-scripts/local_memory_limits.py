"""Look for direct local-memory limit references in archived Linux code."""
from pathlib import Path
import subprocess,re
src=Path('sources')
terms=set()
for header,prefix,base in [('gc_10_1_0','GCMC',0x1260),('mmhub_2_0_0','MMMC',0x1a000)]:
    def get(kind,key):
        h=(src/f'{header}_{kind}-6.19.10.h').read_text()
        return int(re.search(r'^#define\s+'+key+r'\s+(\w+)',h,re.M)[1].rstrip('L'),0)
    key=prefix+'_VM_LOCAL_HBM_ADDRESS_END'
    off=get('offset','mm'+key)
    assert get('offset','mm'+key+'_BASE_IDX')==0
    mask=get('sh_mask',key+'__ADDRESS_MASK')
    assert mask==get('default','mm'+key+'_DEFAULT')==0xfffff
    print(key,hex(off),hex(4*(base+off)),hex(mask))
    for x in (off,base+off):terms.update((x,x*4))
for f in sorted(src.glob('*.c')):
    if f.name.startswith(('gfxhub_v2','mmhub_v2','gmc_v10')):
        print(f,'symbol mentions',f.read_text().count('LOCAL_HBM_ADDRESS_END'))
ko,=Path('logs/ssd-evidence').glob('*.ko')
funcs=set()
fn=''
with subprocess.Popen(['objdump','-d',ko],stdout=subprocess.PIPE,text=True) as proc:
    for l in proc.stdout:
        if l.endswith('>:\n'):
            fn=l.split('<')[-1][:-3]
            if not fn.startswith(('gfxhub_v2','mmhub_v2','gmc_v10')):fn=''
        if fn:
            funcs.add(fn)
            if any(int(v,16) in terms for v in re.findall(r'0x[0-9a-f]+',l.split('\t')[-1])):print(fn,l.strip())
assert proc.returncode==0 and funcs
print('functions scanned',len(funcs))
