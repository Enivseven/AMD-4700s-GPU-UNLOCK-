"""Cross-check command replies against the C0A disassembly, with relocation checks."""
from pathlib import Path
import json,struct
p=Path('logs/xtensa')
def load(q):
 j=json.loads(q.read_text())
 return Path(j['file']).read_bytes(),[x['handler'] for x in j['queues'][2]['entries'][4:6]]
ref,(a,b)=load(next(p.glob('c0a*queues.json')))
for q in sorted(p.glob('*-queues.json')):
 d,(h,k)=load(q)
 assert k-h==b-a==76
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(i):
  assert d[i]&15==1
  return word(((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536))
 def call(i):
  v=int.from_bytes(d[i:i+3],'little')
  assert v&63==0x25
  return (i&~3)+4+4*((v>>6)-(262144 if v>>23 else 0))
 allowed=set()
 for off in [-286,-209,-118,-49,19,96]:
  allowed.update([off+1,off+2])
  assert lit(h+off)==(0x15058 if off==-49 else lit(h+19))
 for off,t in [(11,0x1014),(71,0xfa8),(87,0x1014),(151,0xfa8),(46,h-312),(125,h-312)]:
  assert call(h+off)==t
  allowed.update([off,off+1,off+2])
 assert all(d[h+i]==ref[a+i] for i in range(-312,156) if i not in allowed)
 assert [word(word(0xba0)+24+n) for n in (12,16,20)]==[0x3010998,0x3010564,0x3010528]
 print(q.stem,hex(h),hex(k),hex(lit(h+19)),hex(word(word(0xba0)+24+12)),'matched')
# Isolated single-bit examples. No unrelated transitions, callbacks return as indicated.
for initial,desired,ok in [(0,1,1),(1,1,1),(1,0,1),(0,1,0)]:
 changed=(initial!=desired) and ok
 print('initial',initial,'desired',desired,'callback',ok if initial!=desired else 'skipped','reply bit',int(changed),'active',desired if changed else initial)
