"""Resolve the two-entry maximum sampler by its second source pointer."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 x,=[a for a,s in ops.items() if s=="ssi f3, a9, 0x278"]
 t=val(x-47)
 ptr,=[i for i in range(0,len(d)-3,4) if struct.unpack_from('<I',d,i)[0]==t+0x34c]
 load,=[a for a,s in ops.items() if s.startswith('l32r a10,') and val(a)==ptr-4]
 start=max(a for a,s in ops.items() if a<load and s.startswith('entry '))
 ctx,=[val(a) for a,s in ops.items() if start<a<load and s.startswith('l32r a13,')]
 off=int(next(s for a,s in ops.items() if load<a<load+25 and s.startswith('lsi f4, a9,')).split()[-1],16)
 print(p.name,hex(start),hex(t+0x34c),hex(ptr),hex(ctx),hex(off+4),hex(ctx+off+4))
 assert ops.get(load+15)=='l32i.n a14, a10, 0x0' or ops[load+14]=='l32i.n a14, a10, 0x0'
 block=[s for a,s in ops.items() if load<a<load+34]
 assert 'movf.s f3, f4, b0' in block and f'ssi f3, a9, {hex(off-4)}' in block
 assert 'movi.n a12, 0x2' in [s for a,s in ops.items() if start<a<load]
 print('accumulator references',[hex(i) for i in range(0,len(d)-3,4) if struct.unpack_from('<I',d,i)[0]==ctx+off+4])
 if p.name.startswith('c03'):print('map',hex(val(0x26727)))
 maps=[pc for pc,s in ops.items() if s.startswith('l32r ') and ptr<val(pc)<=ptr+16]
 print('maps',[(hex(pc),hex(val(pc))) for pc in maps])
 m,=maps
 count=int(ops[m+9].split()[-1],16)
 index=struct.unpack_from(f'<{count}I',d,val(m)).index(ctx+off+4)
 assert ops[m+21]=='l32i.n a11, a9, 0x0' and ops[m+30].startswith('ssi f') and ops[m+30].endswith('a10, 0x0')
 print('table words',count,'peak index',index,'byte',hex(index*4))
 export=struct.unpack_from(f'<{count}I',d,val(m))
 sums=struct.unpack_from(f'<{off//4}I',d,0x15360)
 for name,arr in [('export',export),('sums',sums)]:
  print(name,[(i,hex(v),hex(v-t)) for i,v in enumerate(arr) if t+0x138<=v<=t+0x34c or (p.name.startswith('bc') and v==0x108a0)])
 bc=p.name.startswith('bc')
 assert not any(t+0x138<=v<t+0x338 for v in sums+export)
 if bc:
  assert val(0x27791)==0x15360 and val(0x27796)==ctx
  assert sums[34:36]==(0x108a0,0x1087c)
  assert export[186:188]==(ctx+136,ctx+140)
  assert val(0x2795a)==0x3f800000 and ops[0x2796c]=='movi.n a12, 0x2f'
  print('P5 sensor and clock',hex(186*4),hex(187*4),'base',hex(val(0x27969)))
