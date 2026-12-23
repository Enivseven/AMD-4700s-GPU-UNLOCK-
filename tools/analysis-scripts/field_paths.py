"""Cross-reference P5 extra field readers with bounded walks."""
from pathlib import Path
from collections import defaultdict
def classify(ops,before,walk):
 fields=defaultdict(list)
 for l in Path('logs/xtensa/restore-bitfields.txt').read_text().splitlines():
  if not l.startswith('extra '):continue
  _,x,n,*sites=l.split()
  for a in sites:
   pc=int(a,16)
   assert ops[pc][1]=='call8 0x0001cd80'
   entry=max(k for k in ops if k<=pc and ops[k][1].startswith('entry '))
   fields[entry].append((pc,x,n))
 assert sum(map(len,fields.values()))==41
 slices={'startup':before,'event':walk(0x1c410),'before_handshake':walk(0x2a184,0x2a268),'restore':walk(0x2a184),'save':walk(0x2a68c)}
 for root,sites in sorted(fields.items()):
  print('FIELDROOT',hex(root),len(sites),{k:sum(a in s for a,x,n in sites) for k,s in slices.items()},'callers',[hex(k) for k,(_,s) in ops.items() if s==f'call8 0x{root:08x}'])
 for root in [0x27c68,0x2aec8,0x2687c,0x2c44c,0x2b094]:
  seen=walk(root)
  print('FIELDENTRY',hex(root),sum(a in seen for sites in fields.values() for a,x,n in sites),'handshake',0x2a268 in seen,'fixed modulation',0x2af02 in seen,'reported clock stores',list(map(hex,sorted(seen&{0x2afb0,0x2afc3,0x2b0e2}))))
 import struct,json
 d=Path(json.loads(next(Path('logs/xtensa').glob('bc250*queues.json')).read_text())['file']).read_bytes()
 def lit(pc):return struct.unpack_from('<I',d,int(ops[pc][1].split()[-1],16))[0]
 assert lit(0x2aef9)+16==0xf778 and ops[0x2aefc][1]=='const.sf f0, 0x3f000000'
 assert lit(0x2af55)+0x1a0==lit(0x2a25d)+0x3a0==0x1087c
 assert ops[0x2afcc][1]==ops[0x27c93][1]=='call8 0x0001d4e4'
 assert lit(0x1d4f9)==lit(0x27c99)==0x13200
 for k,j in zip([0x1d682,0x1d695,0x1d6b9,0x1d6a8],[0x1d4ed,0x1d4f3,0x1d502,0x1d505]):
  src=lit(0x1d632)+int(ops[k][1].split()[-1],16)
  assert src==lit(0x1d4e7)+int(ops[j][1].split()[-1],16)
  print('FIELDCOEFF',hex(src),hex(k),hex(j))
 assert list(range(lit(0x1d60f),lit(0x1d615),8))==[0x3631,0x3639]
