from pathlib import Path
import runpy,re,csv
root=Path(__file__).resolve().parent
regs=runpy.run_path(str(root/'bc250-index30.py'))['REGS']
ref={}
for line in (root/'bc250-index30.txt').read_text().splitlines():
 v,*r=line.split()
 ref[int(v.split('=')[1])]={k:int(x,16) for k,x in (t.split('=') for t in r)}
local={v:{} for v in range(16)}
s=next(root.glob('round33-2*.log')).read_text()
for v,r,data in re.findall(r'decoder view=(\d+) reg=(\w+) data=([0-9a-f,]+)',s):
 for j,x in enumerate(data.split(',')):
  m=local[int(v)]; k=int(r,16)+j
  assert k not in m
  m[k]=int(x,16)
assert len(ref)==16 and all(len(r)==56 for r in [*local.values(),*ref.values()])
tsv=Path.home()/'ai-projects/amd-4700s-research/logs/live-bios/slot22-umc-all-live.tsv'
src={int(x['destination1_offset'],16)//4-0x1260:x for x in csv.DictReader(tsv.open(),delimiter='\t')}
print('unique local views:',len({tuple(sorted(x.items())) for x in local.values()}))
with (root/'round33-decoder.csv').open('w') as f:
 out=csv.writer(f);out.writerow(['GC_dword','GC101_name','4700S','BC250','differing_views','UMC_byte','4700S_UMC_saved','BC250_UMC_saved'])
 for _,r,name in regs:
  l={local[v][r] for v in local}; b={ref[v][name] for v in ref}
  n=sum(local[v][r]!=ref[v][name] for v in local)
  t=src.get(r,{})
  row=[hex(r),name,'/'.join(map(hex,sorted(l))),'/'.join(map(hex,sorted(b))),n,*[t.get(k,'') for k in ('source_offset','4700s_source','bc250_source')]]
  out.writerow(row)
  if n or t: print(*row)
