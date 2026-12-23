"""Cross-check P5 graphics telemetry users and direct call graph."""
from pathlib import Path
import struct,json,re,collections
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json')):
 j=json.loads(q.read_text())
 d=Path(j['file']).read_bytes()
 off=j['queue_table_raw'][1]+4+(16-1)*8+4
 ptr=struct.unpack_from('<I',d,off)[0]
 print(q.stem,hex(off),hex(ptr))
 assert ptr==(0x2c44c if q.name.startswith('bc250') else 0)
q=p/'bc250-smu0587-queues.json'
d=Path(json.loads(q.read_text())['file']).read_bytes()
ops={int(a,16):s for a,n,s in (l.split('\t') for l in (p/'bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
assert 'FEATURE_DFLL_BTC_CALIBRATION_BIT  29' in Path('sources/linux-v6.18-smu/smu_v11_8_pmfw.h').read_text()
for pc,s in {0x2c46c:'bnez.n a8, 0x0002c490',0x2c48d:'j 0x0002c5c2',0x2c490:'movi.n a10, 0x1d',0x2c492:'call8 0x0001dd34',0x2c495:'beqz.n a10, 0x0002c49a',0x2c497:'call8 0x0002cac0',0x2cc3c:'call8 0x0002c8dc',0x2c8fa:'j 0x0002caa8'}.items():assert ops[pc]==s
assert struct.unpack_from('<I',d,0x171a4)[0]+0x20c==0x115a00c
assert ops[0x2caf2]=='l32r a2, 0x000171a4'
for pc in [0x2cafd,0x2cb39,0x2cb56,0x2cba4]:
 assert re.fullmatch(r'l32i a\d+, a2, 0x20c',ops[pc])
for mask in [0xdd602c7d,0x5d602c3d]:print(hex(mask),'requested bit 29',mask>>29&1)
g=collections.defaultdict(set)
fn=None
for pc,s in ops.items():
 if s.startswith('entry '):fn=pc
 if s.startswith('call8 '):g[fn].add(int(s.split()[1],16))
assert 0x2a2f4 in g[0x2a184]
for root in (0x2a184,0x2c44c):
 seen=set()
 todo=[root]
 while todo:
  x=todo.pop()
  if x not in seen:
   seen.add(x)
   todo.extend(g[x])
 print(hex(root),'direct closure',len(seen),'key functions',sorted(map(hex,seen&{0x2a184,0x2a2f4,0x2cac0,0x26398,0x2c8dc})))
