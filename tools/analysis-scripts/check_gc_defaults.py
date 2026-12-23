"""Audit four recorded C03 probes using the BC GC segment and Linux layouts."""
import json,re,csv,functools,operator
from pathlib import Path
p=Path('logs')
with (p/'live-bc250-2026-11-27/ip-discovery-sysfs.tsv').open() as f:
 row,=[r for r in csv.DictReader(f,delimiter='\t') if r['hw_id']=='11' and r['instance']=='0']
assert [row[k] for k in ('major','minor','revision')]==['10','1','3']
base=int(row['bases'].split(',')[0],16)
def defs(v,kind):
 s=Path(f'sources/gc_{v}_{kind}-6.19.10.h').read_text()
 return {k:int(val,0) for k,val in re.findall(r'^#define\s+(\w+)\s+(0x[0-9a-fA-F]+|\d+)L?\s*$',s,re.M)}
data=[json.loads(line) for line in (p/'ssd-evidence/combined-c03-gate-run.jsonl').read_text().splitlines()]
samples=[r['values'] for r in data if '0x8008' in r.get('values',{})]
assert len(samples)==4 and [int(r['0x387c'],16) for r in samples]==[0,0,3,0]
m=defs('10_1_0','sh_mask')
for v in ('10_1_0','10_3_0'):
 h,d=defs(v,'offset'),defs(v,'default')
 for name,addr in zip(('GRBM_STATUS2','GRBM_STATUS3','GCMC_VM_FB_OFFSET','GCMC_VM_FB_LOCATION_BASE'),(0x8008,0x801c,0xa5ac,0xa600)):
  n='mm'+name
  assert h[n+'_BASE_IDX']==0
  predicted=4*(base+h[n])
  if predicted!=addr:
   assert v=='10_3_0'
   print(v,name,'different offset',hex(predicted),'excluded')
   continue
  assert d[n+'_DEFAULT']==0
  assert all(int(r[hex(addr)],16)==0xffffffff for r in samples)
  print(v,name,hex(addr),'default 0, all four reads 0xffffffff')
  if v=='10_1_0':
   mask=functools.reduce(operator.or_,[x for k,x in m.items() if k.startswith(name+'__') and k.endswith('_MASK')])
   print('  outside named fields',hex(mask^0xffffffff))
