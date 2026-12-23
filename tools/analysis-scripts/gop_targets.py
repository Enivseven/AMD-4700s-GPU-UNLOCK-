"""Resolve attempted writes from saved P5 replay against BC IPD and nearby Linux revisions."""
from pathlib import Path
from collections import defaultdict
import re,runpy,ast
ip=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse'](Path('logs/ssd-evidence/bc250-reference-ipd.bin'))
assert ip['binary']['checksum_ok'] and ip['binary']['tables'][0]['checksum_ok']
names=defaultdict(list)
for name,rev in [('GC','gc_10_1_0'),('MMHUB','mmhub_2_0_0')]:
 block,=[i for i in ip['ips'] if i['name']==name and i['instance']==0]
 print(name,block['version'],rev)
 vals={k:int(v,0) for k,v in re.findall(r'^#define\s+(mm\w+)\s+(0x[\da-fA-F]+|\d+)\b',Path(f'sources/{rev}_offset-6.19.10.h').read_text(),re.M)}
 for k,v in vals.items():
  idx=vals.get(k+'_BASE_IDX')
  if idx is not None and idx<len(block['bases']):
   names[4*(int(block['bases'][idx],16)+v)].append(k)
runs=[]
for line in Path('logs/xtensa/gop-profiles.txt').read_text().splitlines():
 if line.startswith('CASE '):wr=defaultdict(list)
 if line.startswith('PROFILE_WR '):
  targets={int(x,16) for x in ast.literal_eval(line.split(' ',1)[1])}
  assert targets=={k for k in wr if 0<k<0x80000000}
  runs.append(wr)
 if re.match('^0x[0-9a-f]+ WR ',line):
  pc,_,a,v=line.split()
  wr[int(a,16)].append(int(v,16))
assert len(runs)==8
for i,r in enumerate(runs):
 m=sorted(set(r)&names.keys())
 print(i,len(m),'mapped',len([k for k in r if 0x9000<=k<0xb000 and k not in names]),'unmapped near GC')
 if i==0:
  for k in sorted(r):
   if k in names or 0x9000<=k<0xb000:
    print(hex(k),','.join(names.get(k,[])) or '?',*[','.join(map(hex,runs[j].get(k,[]))) for j in (0,4)])
snap={int(row.split()[0],16)-0x1100000:row.split()[1] for row in Path('logs/xtensa/p5-snapshot-names.txt').read_text().splitlines()[1:]}
assert len(snap)==63
for i,r in enumerate(runs):
 hit=set(r)&snap.keys()
 print('snapshot',i,len(hit))
 if i in (0,4):
  print('missing',[(hex(k),snap[k]) for k in snap if k not in hit])
  print('additional GC',[(hex(k),names[k]) for k in sorted(r) if k in names and k not in hit and k<0x68000])
static={int(line.split()[0],16)-0x1100000 for line in Path('logs/xtensa/p5-atom-snapshot.txt').read_text().splitlines() if line.startswith('0x')}
assert len(static)==54
for i,r in enumerate(runs):
 assert set(r)&snap.keys()==(set() if i%4>=2 else static-{0xa8d0,0xa8d4})
for line in Path('logs/xtensa/gop-df.txt').read_text().splitlines():
 if line.startswith('CASE '):seen=set()
 if re.match('^0x[0-9a-f]+ WR ',line):seen.add(int(line.split()[2],16))
 if line.startswith(('DF ','HOLE ')):
  active=line.startswith('HOLE ') or int(line.split()[1],16)&1
  assert seen&snap.keys()==(static if active else static-{0xa8d0,0xa8d4})
  print(line,len(seen&snap.keys()))
# Identify the nine snapshot addresses outside the static command 22 set.
gus=set(range(0x33114,0x33128,4))
linux={0xa608,0xa60c,0xa610,0xa61c}
assert snap.keys()-static==gus|linux
hub=Path('sources/gfxhub_v2_0-v6.12.c').read_text().split('static int gfxhub_v2_0_gart_enable')[0]
for k in sorted(linux):
 line,=[l for l in hub.splitlines() if 'WREG32_SOC15(GC, 0, '+snap[k]+',' in l]
 print(hex(k),line.strip())
d=next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()
raw={i for i in range(len(d)-1) if int.from_bytes(d[i:i+2],'little')*4 in gus}
assert raw=={0xcabc,0xcd9d}
cfg=Path('logs/xtensa/atom77-cfg.txt').read_text().splitlines()
for a in sorted(raw):
 line,=[l for l in cfg if l.startswith(hex(a)+' jump ')]
 assert bytes.fromhex(line.split()[3])==d[a:a+3]
 print(line)
