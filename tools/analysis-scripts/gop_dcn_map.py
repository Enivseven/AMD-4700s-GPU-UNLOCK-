"""Cross-check BC-250 ATOM targets with saved discovery and upstream DCN maps."""
import re,runpy,hashlib
from collections import defaultdict
from pathlib import Path
ip=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse'](Path('logs/ssd-evidence/bc250-reference-ipd.bin'))
assert ip['binary']['checksum_ok'] and ip['binary']['tables'][0]['checksum_ok']
block,=[i for i in ip['ips'] if i['name']=='DMU']
assert block['version']=='2.0.3'
bases=[int(x,16) for x in block['bases']]
maps=[]
for version in ('2_0_3','2_0_0','2_1_0'):
 f=Path(f'sources/dcn_{version}_offset-v6.12.h')
 print(hashlib.sha256(f.read_bytes()).hexdigest(),f)
 vals={k:int(v,0) for k,v in re.findall(r'^#define\s+(mm\w+)\s+(0x[\da-fA-F]+|\d+)\b',f.read_text(),re.M)}
 names=defaultdict(list)
 for k,v in vals.items():
  idx=vals.get(k+'_BASE_IDX')
  if idx is not None and idx<len(bases):names[4*(bases[idx]+v)].append(k)
 maps.append(names)
def lookup(a):
 return ' | '.join(','.join(m[a]) or '-' for m in maps)
runs=[]
for line in Path('logs/xtensa/gop-profiles.txt').read_text().splitlines():
 if line.startswith('CASE '):runs.append([])
 if re.match('^0x[0-9a-f]+ WR ',line):
  pc,_,a,v=line.split();p=int(pc,16)
  if 0xb1ee<=p<0xb294 or 0xacd4<=p<0xad2e:runs[-1].append((pc,int(a,16),v))
 if line.startswith("PROFILE_WR "):runs[-1].append(None)
runs=[r[:-1] for r in runs if r and r[-1] is None]
assert len(runs)==8
for i,r in enumerate(runs):print('run',i,len(r),'exact hits',sum(bool(maps[0][a]) for _,a,_ in r))
for pc,a,v in dict.fromkeys(x for r in runs for x in r):print(pc,hex(a),v,lookup(a))
for a in [0x17800,0x1780c,0x177c4,0x17b60,0x17b6c,0x155bc,0x159bc,0x3b108]:print('extra',hex(a),lookup(a))
masks=Path('sources/dcn_2_0_3_sh_mask-v6.12.h')
print(hashlib.sha256(masks.read_bytes()).hexdigest(),masks)
fields={k:int(v,16) for k,v in re.findall(r'^#define\s+(\w+_MASK)\s+(0x[\da-fA-F]+)',masks.read_text(),re.M)}
for run in runs:
 assert run==runs[0] and len(run)==30
 assert {a for _,a,_ in run if not maps[0][a]}=={0x14404,0x14604}
for j in range(4):
 for off,name in [(0x3b2b,'DET_MEM_PWR_LS_MODE'),(0x3b40,'CROB_MEM_PWR_LS_MODE')]:
  key=maps[0][4*(off+j*220)][0][2:]+'__'+name+'_MASK'
  assert fields[key]==0x30
for j in range(2):
 for name,v in [('OTG_DISABLE_POINT_CNTL',0x300),('OTG_CURRENT_MASTER_EN_STATE',0x10000),('OTG_MASTER_EN',1)]:
  assert fields[f'OTG{j}_OTG_CONTROL__{name}_MASK']==v
snap={int(row.split()[0],16)-0x1100000 for row in Path('logs/xtensa/p5-snapshot-names.txt').read_text().splitlines()[1:]}
credits={0x9dcc,0x9dd4,0x9dd8,0xabe8,0x330d0,*range(0x33114,0x33128,4)}
assert len(snap)==63 and not {a for _,a,_ in runs[0]}&(snap|credits)
print('direct intersection with 63 SMU words and credit targets empty')
tests={}
for row in Path('logs/xtensa/gop-credit-tests.txt').read_text().splitlines():
 if row.startswith('FAULT '):
  _,device,mask=row.split();events=[];tests[device,int(mask)]=events
 if re.match('^0x[0-9a-f]+ (RD|WR) ',row):
  pc,op,a,v=row.split();events.append((pc,op,int(a,16),v))
assert len(tests)==16
for (device,mask),events in tests.items():
 assert [e[:3] for e in events]==[e[:3] for e in tests[device,0]]
 assert [(pc,a,v) for pc,op,a,v in events if op=='WR' and (0xb1ee<=int(pc,16)<0xb294 or 0xacd4<=int(pc,16)<0xad2e)]==runs[0]
 if mask==7:
  print(device,'all blocked credit accesses',[(p,op,hex(a),v) for p,op,a,v in events if a in credits])
  print('changed writes',[(p,hex(a),v) for (p,op,a,v),orig in zip(events,tests[device,0]) if op=='WR' and v!=orig[3]][:15])
