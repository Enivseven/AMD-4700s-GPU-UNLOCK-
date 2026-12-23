"""Audit selector and value array separation in the archived SMUs."""
from pathlib import Path
import struct,json,re
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(p.read_text())
 d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(pc):return word(int(ops[pc].split()[-1],16))
 ids=struct.pack('<20I',13,0,1,2,3,4,5,6,7,10,24,19,20,21,22,23,11,8,9,12)
 assert d.count(ids)==1
 base=d.index(ids)-8
 refs=[k for k,s in ops.items() if s.startswith('l32r ') and base<=lit(k)<base+88]
 work,bulk,setref,getref,last=refs
 assert all(lit(k)==base for k in refs)
 funcs=[max(i for i,s in ops.items() if i<=k and s.startswith('entry ')) for k in refs]
 print(p.stem,hex(base),list(map(hex,funcs)),hex(lit(bulk+14)-base))
 for i,start in enumerate(j['queue_table_raw']):
  limit=struct.unpack_from('<H',d,word(0xb84)+252+i*2)[0]
  for m in range(limit):
   h=word(start+8*m)
   if h in funcs:print('raw',i,hex(m),hex(h))
 for f in funcs:
  end=min(i for i,s in ops.items() if i>f and s.startswith('entry '))
  print(hex(f),[s for i,s in ops.items() if f<=i<end and s.startswith(('ssi','s32i','s8i','s16i'))])
  shape=[re.sub('0x[0-9a-f]{8}', '@',s) for i,s in ops.items() if f<=i<end]
  if p.name.startswith('bc250'):globals()['ref'+str(funcs.index(f))]=shape
  else:assert shape==globals()['ref'+str(funcs.index(f))],hex(f)
 assert lit(bulk+14)==base+0x14c
 assert ops[funcs[2]+57]==f'call8 0x{funcs[0]:08x}'
 assert ops[funcs[0]+24]==f'j 0x{funcs[0]+185:08x}'
 for i in range(1,21):
  sel=word(base+4*i+4)
  dst=base+12*i+0x140
  assert dst==lit(bulk+14)+(i-1)*12 and dst>=base+88
  print('index',i,'selector',sel,'float',hex(dst),'special' if sel in (19,20) else 'normal')
