"""Compare thermal writer and sampler using standard Xtensa LX SSXU semantics."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 x,=[a for a,s in ops.items() if s=="ssi f3, a9, 0x278"]
 bc=p.name.startswith('bc')
 w=next(a for a,s in ops.items() if x<a<x+80 and s.startswith('ssxu f4'))
 b=val(x+21 if bc else x+15)
 r=next(a for a,s in ops.items() if x<a and s=='lsi f7, a11, 0x1c')
 print(p.name,hex(w),d[w:w+3].hex(),hex(b),hex(r))
 base=val(x+18 if bc else x-23)
 ids=[d[base+128+376*i] for i in range(8)]
 assert ids==[9,10,11,12,41,42,43,44]
 assert d[w:w+3]==bytes.fromhex('c04958') and ops[w]=='ssxu f4, a9, a12'
 assert ops[x-54]=='movi a12, 0x178'
 rd=max(pc for pc in ops if pc<r and ops[pc].startswith('l32r a11,'))
 assert val(rd)+28==b
 stores={b+376*(i+1):n for i,n in enumerate(ids)}
 reads=[b+376*i for i in range(8)]
 print('LX alias by sampler slot',[stores.get(a) for a in reads])
 print('indexed readers',[(hex(pc),hex(z)) for pc,s in ops.items() if s.startswith('l32r ') and val(pc)==b for z in ops if pc<z<pc+80 and ops[z].startswith('lsxu ')])
 u,=[pc for pc,s in ops.items() if s.startswith('l32r a11,') and val(pc)==b and ops.get(pc+56)=='lsxu f5, a9, a15']
 assert [ops[u+i] for i in [9,12,26,28,46,53,62,65]]==['movi a15, 0x178','movi a4, 0x5e0','movi.n a8, 0x4','mov.n a9, a11','add.n a11, a11, a4','loopgtz a8, 0x%08x'%(u+68),'add.s f3, f4, f5','ssip f3, a10, 0x4']
 print('grouped loads',[[stores[b+1504*g+376*(i+1)] for i in range(4)] for g in range(2)])
 print('dest',hex(val(u+6)-32),hex(val(u+71)),hex(val(u+6)-32-val(u+71)))
 if p.name.startswith('c03'):
  for a in (0x270df,0x270e4,0x270fc,0x2712f,0x2761c): print(hex(a),hex(val(a)))
  print(d[0x27138:0x2713e].hex())
 dest=val(u+6)-32
 hits=[a for a,s in ops.items() if s.startswith('l32r a11,') and val(a)==dest and ops.get(a+3,'').startswith('movi a12,')]
 print('copies',[(hex(a),ops[a+3],ops.get(a+6)) for a in hits])
 print('scale',[(hex(a),hex(val(a-5))) for a,s in ops.items() if s.startswith('l32r a4,') and val(a)==dest and ops.get(a-5,'').startswith('l32r ')])
 a,=[q for q,s in ops.items() if s.startswith('l32r a4,') and val(q)==dest and ops.get(q-5,'').startswith('l32r ')]
 print('factor',struct.unpack_from('<f',d,val(a-5)),ops[a+15],ops[a+56],ops[a+59],ops[a+62])
 copy=a+(125 if bc else 121)
 print(hex(copy),hex(val(copy)),ops[copy+(9 if bc else 3)])
 assert struct.unpack_from('<f',d,val(a-5))[0]==1
 assert [ops[a+i] for i in [56,59,62]]==['lsi f5, a9, 0x0','mul.s f4, f5, f0','ssip f4, a9, 0x4']
 assert val(copy)==dest and ops[copy+(9 if bc else 3)]=='movi a12, 0x328'
 if p.name.startswith('c03'):
  print([(hex(pc),hex(val(pc))) for pc,s in ops.items() if 0x26fcc<=pc<=0x270c0 and s.startswith('l32r ')])
 if p.name.startswith('c03'):
  for pc in (0x24d57,0x24db5,0x2513c,0x25144,0x2514c,0x2706c):
   if ops.get(pc,'').startswith('l32r'):
    q=val(pc)
    print(hex(pc),hex(q),[hex(i) for i in struct.unpack_from('<5I',d,q)])
 j,=[pc for pc,s in ops.items() if s=='lsiu f15, a3, 0x4' and ops.get(pc+12)=='ssip f12, a4, 0x20']
 assert val(j-54)==dest+40 and val(j-177)==dest
 assert [ops[j+i] for i in (-12,-10,15)]==['movi.n a13, 0x15','movi a9, 0x178',f'bnei a7, 0x8, 0x{j-42:08x}']
 assert [ops[j+i] for i in (-85,-82,-65)]==['ssi f1, a11, 0x2c8','ssi f0, a11, 0x2e8','ssi f5, a11, 0x308']
 assert val(j-148)-val(j-151)==440
 assert val(j-139)+0x1fc==val(j-151)-32
 print('source records',hex(val(j-49)),hex(val(j-151)-32),'factor',struct.unpack_from('<f',d,val(j-37))[0])
 offsets=[40+32*n+4*slot for slot in range(8) for n in range(24)]
 assert sorted(offsets)==list(range(40,808,4))
