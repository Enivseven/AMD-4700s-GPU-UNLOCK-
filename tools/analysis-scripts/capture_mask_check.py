"""Cross-check raw read values against comparative register field coverage."""
from pathlib import Path
import contextlib,io,runpy,json,re,functools,operator
with contextlib.redirect_stdout(io.StringIO()):
 data=runpy.run_path('scripts/rlc_capture_coverage.py')
p=data['p']
paired=json.loads((p/'paired-mmhub-gfxhub-fb-readonly.json').read_text())
for block,version,ip,names in [
 ('gc','10_1_0','GC','GRBM_STATUS2 GRBM_STATUS3 GCMC_VM_FB_OFFSET GCMC_VM_FB_LOCATION_BASE GCMC_VM_FB_LOCATION_TOP'),
 ('gc','10_3_0','GC','GRBM_STATUS2 GRBM_STATUS3 GCMC_VM_FB_OFFSET GCMC_VM_FB_LOCATION_BASE GCMC_VM_FB_LOCATION_TOP'),
 ('mmhub','2_0_0','MMHUB','MMMC_VM_FB_OFFSET MMMC_VM_FB_LOCATION_BASE MMMC_VM_FB_LOCATION_TOP')]:
 prefix='sources/'+block+'_'+version
 def defs(file):return {k:int(v,0) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[0-9a-fA-F]+|[0-9]+)L?\s*$',Path(file).read_text(),re.M)}
 offsets=defs(prefix+'_offset-6.19.10.h')
 masks=defs(prefix+'_sh_mask'+('-v6.12.h' if version=='10_3_0' else '-6.19.10.h'))
 defaults=defs(prefix+'_default-6.19.10.h')
 for name in names.split():
  addr=set()
  for f in p.glob('bc250*ipd.bin'):
   rec,=[r for r in data['parse'](f)['ips'] if r['name']==ip]
   addr.add(4*(int(rec['bases'][offsets['mm'+name+'_BASE_IDX']],0)+offsets['mm'+name]))
  a,=addr
  fields=[v for k,v in masks.items() if k.startswith(name+'__') and k.endswith('_MASK')]
  mask=functools.reduce(operator.or_,fields)
  default=defaults['mm'+name+'_DEFAULT']
  vals=[v for rows in data['captures'].values() for k,v in rows if k==a]
  donor=paired['0x13fe'].get(hex(a))
  print(version,name,hex(a),'fields',len(fields),'mask',hex(mask),'default',hex(default),'reads',len(vals),'values',list(map(hex,set(vals))),'outside mask',list(map(hex,{v&~mask for v in vals})),'BC',donor)
