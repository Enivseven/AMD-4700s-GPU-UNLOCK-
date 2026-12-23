"""Cross-reference P5 fixed addresses with indexed clock descriptors."""
from pathlib import Path
import struct,json
p=Path("logs/xtensa")
for q in sorted(p.glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 w=lambda a:struct.unpack_from('<I',d,a)[0]
 base=d.index(struct.pack('<I',0x5b114))
 records=[w(base+i*28) for i in range(27)]
 rows=d[base-20:base+27*28-20]
 if name=='bc250':ref=rows
 print(name,[(i//28,i%28) for i,(a,b) in enumerate(zip(ref,rows)) if a!=b][:15])
 for pc,s in ops.items():
  if s=='l8ui a3, a9, 0x80' and ops.get(pc-6)=='subx8 a9, a2, a2':
   entry=pc-12
   print(hex(entry),[hex(k) for k,v in ops.items() if v==f'call8 0x{entry:08x}'])
 assert rows==ref and len(rows)==756
 assert w(int(ops[entry+3].split()[-1],16))+128==base-20
 assert ops[entry+151]=='retw.n'
 import re,hashlib
 shape=[re.sub('0x[0-9a-f]{8}','T',s) for k,s in ops.items() if entry<=k<=entry+151]
 if name=='bc250':pattern=shape
 assert pattern==shape
 ids=[i for i in range(27) if rows[i*28]==7]
 print('table',hashlib.sha256(rows).hexdigest(),'record7',ids,'instructions',len(shape))
 assert ids==[25,26]
 raw=[]
 for i,c in enumerate(d[:-2]):
  if c&15!=5 and c&63!=6:continue
  delta=((int.from_bytes(d[i:i+3],'little')>>6)^131072)-131072
  dst=(i&~3)+4+4*delta if c&15==5 else i+4+delta
  if dst==entry:raw.append(i)
 print('raw',[(hex(k),ops.get(k),ops.get(k-2)) for k in raw],'ptr',d.find(struct.pack('<I',entry)))
 assert raw==([0x2b10c,0x2b111] if name=='bc250' else [])
 assert d.find(struct.pack('<I',entry))<0
 def literal(pc):return w(int(ops[pc].split()[-1],16))
 def target(pc):return int(ops[pc].split()[-1],16)
 calc=target(entry+0x8c)
 early,=[pc-0x71 for pc,s in ops.items() if s==f'call8 0x{calc:08x}' and ops.get(pc-3)=='s8i a12, a3, 0x80']
 print('early',hex(early),'calc',hex(calc),'row',hex(literal(calc+3)+120),hex(base-20))
 print('bytes',rows[700:].hex())
 print('calls',[(hex(k),ops.get(k-2)) for k,v in ops.items() if v==f'call8 0x{early:08x}'])
 decode=target(calc+0x40)
 print('decoder',hex(decode),hex(literal(decode+3)),hex(literal(decode+0x50)))
 print('next',[(hex(k),ops[k+3]) for k,v in ops.items() if v==f'call8 0x{early:08x}'])
 assert literal(calc+3)+120==base-20 and literal(early+0x3a)+126==base+25*28-18
 assert target(early+0x37)==target(entry+0x63)
 assert literal(decode+3)==0x3e800000 and literal(decode+0x50)==0x43000000
 for root,span in ((early,0x7c),(calc,0x70),(decode,0x54)):
  seq=[re.sub('0x[0-9a-f]{8}','T',s) for k,s in ops.items() if root<=k<root+span]
  if name=='bc250':
   if root==early:patterns={}
   patterns[span]=seq
  assert patterns[span]==seq
 def divisor(i):
  if i<=64:return i/4
  if i<=96:return i/2-16
  if i<=126:return i-64
  return 128
 def model(word,status,flag):
  code=(word>>20)&127
  if code==0:return (0,0)
  first=1/divisor(code)
  return (first,first/(1<<(status&7) if flag else 1))
 for i in ids:
  assert rows[28*i+5]==1 and rows[28*i+24]==0
  assert literal(entry+3)+28*i+0x98==base-20+28*i+24
  assert literal(calc+3)+28*i+0x90==base-20+28*i+24
 assert literal(early+0x3a)+128==base-20+25*28+4
 assert ops[calc+46].startswith('bnez.n a10,') and target(calc+46)==calc+113
 lut=literal(calc+113)+504
 print('alternate lookup',hex(lut),struct.unpack_from('<6f',d,lut))
 for code in range(128):
  for low in range(8):
   first,second=model(code<<20,low,1)
   assert first==second*(1<<low)
 print('1024 main-path cases, all ones normalized',model(0xffffffff,0xffffffff,1))
 calls=sorted(k for k,v in ops.items() if v==f'call8 0x{calc:08x}')
 assert len(calls)==13
 init=calls[0]-0x37
 row=base-20
 assert literal(init)+124==row and ops[init+5]=='movi.n a6, 0x1b'
 assert target(init+63)==init+7
 assert [target(init+x) for x in (27,30,52,58)]==[130,126,128,28]
 assert literal(calls[3]-252)+128==literal(calls[11]-100)+120==row
 assert [target(calls[3]-10),target(calls[3]-5),target(calls[11]-3)]==[130,134,124]
 fixed=[]
 for off in (156,200,276):
  fn=entry+off
  for delta in ([0] if off==156 else [0,33]):
   loc=literal(fn+3)+target(fn+22+delta)
   assert target(fn+25+delta)==target(fn+22+delta)+1
   j,b=divmod(loc-row,28)
   assert b==24 and ops[fn+22+delta].startswith('s8i a2,')
   fixed.append(j)
 assert fixed==[14,15,17,16,18]
 print('init loop',hex(init),'fields 6,2,4; indexed fields 2,6,4; fixed source rows',fixed)
 setter=entry-0x120
 assert literal(setter+9)+128==row+24
 assert literal(setter+12)+0x254==row+20
 assert ops[setter+119]=='s8i a9, a7, 0x80' and ops[setter+128]=='s8i a8, a7, 0x81'
 refs=[k for k,v in ops.items() if v==f'call8 0x{setter:08x}']
 print('source setter',hex(setter),'ptr',d.find(struct.pack('<I',setter)),[(hex(k),ops.get(k-4),ops.get(k-6)) for k in refs])
 assert len(refs)==3 and d.find(struct.pack('<I',setter))<0
 assert [ops[k-4] for k in refs[1:]]==['movi.n a10, 0x17','movi.n a10, 0x16']
 assert [ops[refs[0]-i] for i in [12,10,8,6,3]]==['mov.n a10, a2','mov.n a11, a1','movi.n a9, 0x0','s8i a9, a1, 0x0','s8i a9, a1, 0x1']
 print('nearby literal references',[(hex(k),literal(k)-row) for k,s in ops.items() if s.startswith('l32r ') and -160<=literal(k)-row<756])
