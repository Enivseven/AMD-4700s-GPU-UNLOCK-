"""Decode raw indices using the bounds and stride in the Xtensa dispatcher."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
print('image queue msg descriptor handler worker_byte required_mask direct previous_word')
for q in sorted(p.glob('*-queues.json')):
 j=json.loads(q.read_text())
 d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 for pc,s in {0xecd:'l16ui a8, a8, 0xfc',0xed6:'bltu a10, a8, 0x00000ee3',0xee3:'addx8 a11, a10, a11',0xeea:'l8ui a12, a11, 0x5',0xeff:'extui a12, a12, 0x0, 0x7',0xf24:'ball 0x00000f31, a10, a12',0xf36:'bbci a10, 0x7, 0x00000f40',0xf40:'l8ui a11, a11, 0x4',0xf4d:'call8 0x000026b4',0x2710:'extui a8, a10, 0x0, 0x4'}.items():assert ops[pc]==s
 for i,start in enumerate(j['queue_table_raw']):
  assert start==word(word(0xb88)+0x1fc+4*i)
  limit=struct.unpack_from('<H',d,word(0xb84)+252+i*2)[0]
  prior=next(x for x in j['queues'] if x['queue_start']==start)['entries']
  assert limit==len(prior)
  for m in range(limit):
   addr=start+8*m
   h,w,f=struct.unpack_from('<IBB',d,addr)
   assert word(addr+4)==w+256*f
   if m:
    assert word(addr-4)==prior[m-1]['gate']
    if prior[m-1]['handler']:assert prior[m-1]['handler']==h
   print(q.stem.split('-')[0],i,hex(m),hex(addr),hex(h),w,f&127,f>>7,hex(word(addr-4)) if m else '-')
