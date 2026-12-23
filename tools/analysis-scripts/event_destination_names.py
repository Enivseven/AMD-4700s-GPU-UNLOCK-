"""Conditional names under BC discovery segment mappings. Offline only."""
from pathlib import Path
import runpy,re,collections
parse=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse']
files={'GC':'gc_10_1_0_offset-6.19.10.h','DMU':'dcn_2_0_3_offset-v6.12.h','SMUIO':'smuio_11_0_6_offset.h','THM':'v612-thm_11_0_2_offset.h','MMHUB':'mmhub_2_0_0_offset-6.19.10.h'}
for path in sorted(Path('logs/ssd-evidence').glob('bc250-*-ipd.bin')):
 p=parse(path)
 assert p['binary']['checksum_ok'] and p['binary']['tables'][0]['checksum_ok']
 names=collections.defaultdict(list)
 print(path)
 for ip in p['ips']:
  if ip['name'] not in files:continue
  header=Path('sources')/files[ip['name']]
  defs={k:int(v,0) for k,v in re.findall(r'^#define\s+((?:mm|reg)\w+)\s+(0x[\da-fA-F]+|\d+)\s*$',header.read_text(),re.M)}
  count=0
  for k,v in defs.items():
   j=defs.get(k+'_BASE_IDX')
   if j is None or j>=len(ip['bases']):continue
   base=int(ip['bases'][j],16)
   if base>=0x40000:continue
   names[0x1100000+4*(base+v)].append(k)
   count+=1
  print(header.name,ip['version'],count)
  assert count
 for i in [11,12,15,16,18,35,40,41]:
  for off in [8,384]:
   dest=0x1100000+i*4096+off
   print(hex(i),hex(dest),'flag',1 if off==8 else 4,*names[dest])
 assert 'mmDB_DEPTH_VIEW' in names[0x1128008]
