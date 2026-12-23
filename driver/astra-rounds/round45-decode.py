"""Decode the combined attempt and repeated BC-250 readings with the local GC10.1 headers."""
from pathlib import Path
import re,csv,sys
b=Path(__file__).parent
gc=Path(sys.argv[1])
def defs(kind):
 return {k:int(v,16) for k,v in re.findall(r'^#define\s+(\w+)\s+(0x[0-9a-fA-F]+)',(gc/f'gc_10_1_0_{kind}.h').read_text(),re.M)}
mask,default=defs('sh_mask'),defs('default')
log=(b/'round45-combined.log').read_text()
ref=(b/'bc250-sdp-repeat.txt').read_text()
rows=[dict(re.findall(r'(\w+)=(0x\w+)',l)) for l in log.splitlines() if 'link phase=' in l]
assert len(rows)==4
with (b/'round45-fields.csv').open('w') as f:
 out=csv.writer(f)
 out.writerow(['register','field','bits','4700S','BC250','reset'])
 for key,reg in [('gus_err','GUS_ERR_STATUS'),('misc','GUS_MISC'),('misc2','GUS_MISC2'),('gus_en','GUS_SDP_ENABLE'),('gus_credits','GUS_SDP_CREDITS'),('ea_credits','GCEA_SDP_CREDITS')]:
  vals={int(r[key],16) for r in rows}
  refs=[int(v,16) for v in re.search(r'^'+reg+r' seg\d \w+ (.*)$',ref,re.M)[1].split()]
  assert len(vals)==1 and len(refs)==3 and len(set(refs))==1
  raw=vals.pop(),refs[0],default['mm'+reg+'_DEFAULT']
  print(reg,*map(hex,raw))
  for k,m in mask.items():
   if k.startswith(reg+'__') and k.endswith('_MASK'):
    name=k[:-5]
    shift=mask[name+'__SHIFT']
    value=[(x&m)>>shift for x in raw]
    out.writerow([reg,name.split('__')[1],f'{m.bit_length()-1}:{shift}',*value])
    if value[0]!=value[1] or reg=='GUS_ERR_STATUS':print(name,*value)
