"""Resolve single-record callback arguments and constant page arithmetic."""
from pathlib import Path
import csv,json,struct
root=Path('logs/xtensa')
tables=list(csv.DictReader((root/'event-four-tables.tsv').open(),delimiter='\t'))
for f in sorted(root.glob('*-queues.json')):
 d=Path(json.loads(f.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in f.with_name(f.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(pc):
  x=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  assert d[pc]&15==1 and int(ops[pc].split()[-1],16)==x
  return word(x)
 h,=[a-12 for a,s in ops.items() if s=='movi a6, 0x7bc']
 assert ops[h]=='entry a1, 0x20'
 assert (lit(h+6),lit(h+15))==(0xfffff,0xfffe00)
 for delta,ins in [(9,'movi a7, 0x78c'),(23,'l8ui a10, a2, 0x0'),(26,'slli a9, a10, 0xc'),(47,'l32i a11, a9, 0x200'),(111,'l32i a12, a9, 0x200')]:
  assert ops[h+delta]==ins
 tabs=[int(t['base'],0) for t in tables if t['build']==f.stem]
 callbacks=[word(t+4) for t in tabs[1:3]]
 rec,={lit(a+3) for a in callbacks}
 assert all(ops[a+6]=='movi.n a11, 0x1' for a in callbacks)
 assert ops[callbacks[1]+8]==f'call8 0x{h:08x}'
 calls=[a for a,s in ops.items() if s==f'call8 0x{h:08x}']
 page=0x1000000+(d[rec]<<12)
 print(f.stem,'helper',hex(h),'calls',*[hex(x) for x in calls],'single record',hex(rec),d[rec:rec+3].hex(),'polls',hex(page+0x7bc),hex(page+0x78c),'pointers',d.count(struct.pack('<I',h)))
 for off,reg in [(26,'a6'),(90,'a7')]:
  assert [ops[h+off+i] for i in [0,3,5,8,10]]==['slli a9, a10, 0xc',f'add.n a9, a9, {reg}','and a9, a9, a5','add.n a9, a9, a4','memw']
 for off,reg in [(50,'a11'),(114,'a12')]:
  assert ops[h+off]==f'bnez {reg}, 0x{h+off-6:08x}'
 raw=[pc for pc in range(len(d)-2) if d[pc]&63==0x25 and (((pc&~3)+4+4*(int.from_bytes(d[pc:pc+3],'little')>>6)-h)%0x100000)==0]
 assert set(calls)<=set(raw)
 print('additional raw call8 candidates',[(hex(pc),ops.get(pc)) for pc in raw if pc not in calls])
