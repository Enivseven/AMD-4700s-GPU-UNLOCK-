"""Classify archived BAR reads using BC segment bases and two nearby layouts."""
from pathlib import Path
import runpy,re,json
root=Path('logs/ssd-evidence')
ip=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse'](root/'bc250-reference-ipd.bin')
assert ip['binary']['checksum_ok'] and ip['binary']['tables'][0]['checksum_ok']
gc,=[i for i in ip['ips'] if i['name']=='GC' and not i['instance']]
print('reference',gc['version'])
runs={e['event']:e['values'] for e in map(json.loads,(root/'combined-c03-gate-run.jsonl').read_text().splitlines()) if 'values' in e}
assert list(runs)==['baseline','prepared','combined','restored']
paired=json.loads((root/'paired-mmhub-gfxhub-fb-readonly.json').read_text())
def defs(f):
 return {k:int(v,0) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[\da-fA-F]+|\d+)L?\b',Path('sources',f).read_text(),re.M)}
for name in ['GRBM_STATUS2','GRBM_STATUS3','GCMC_VM_FB_OFFSET','GCMC_VM_FB_LOCATION_BASE','GCMC_VM_FB_LOCATION_TOP']:
 union=0;addrs=[]
 for rev,suffix in [('10_1_0','6.19.10'),('10_3_0','v6.12')]:
  offsets=defs('gc_'+rev+'_offset-6.19.10.h')
  masks=defs('gc_'+rev+'_sh_mask-'+suffix+'.h')
  key='mm'+name
  addrs.append(4*(int(gc['bases'][offsets[key+'_BASE_IDX']],16)+offsets[key]))
  fields=[v for k,v in masks.items() if k.startswith(name+'__') and k.endswith('_MASK')]
  assert fields
  for v in fields:union|=v
 a,other=addrs
 vals=[int(r[hex(a)],16) for r in runs.values() if hex(a) in r]
 if hex(a) in paired['0x13fd']:
  vals.append(int(paired['0x13fd'][hex(a)],16))
  assert not int(paired['0x13fe'][hex(a)],16)&~union
 assert vals and all(v==0xffffffff for v in vals)
 print(hex(a),hex(other),name,len(vals),'ones outside both field maps',hex(0xffffffff^union))
writes={int(a,16) for a in re.findall(r'^0x[0-9a-f]+ WR (0x[0-9a-f]+) ',Path('logs/xtensa/gop-profiles.txt').read_text(),re.M)}
assert {0xa5ac,0xa600,0xa604}<=writes and not {0xa51c,0xa570,0xa574}&writes
print('BC GOP traces use the 10.1-style framebuffer triple only')
