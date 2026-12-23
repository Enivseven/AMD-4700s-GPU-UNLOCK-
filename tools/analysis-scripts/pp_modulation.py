"""Compare clock adjustment helpers and nearby selector loads across six SMU images."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 def shape(a):
  end=min(x for x in ops if x>a and ops[x].startswith('entry '))
  return [re.sub('0x[0-9a-f]{8}', 'target',ops[x]) for x in ops if a<=x<end]
 if p.name.startswith('bc'):
  ref={a:shape(a) for a in (0x24020,0x24410,0x2445c,0x24a4c,0x24afc)}
 print(p.name)
 for a,ss in ref.items():
  starts=[x for x in ops if ops[x]==ss[0] and re.sub('0x[0-9a-f]{8}','target',ops.get(x+3,''))==ss[1] and ops.get(x+6)==ss[2]]
  print(hex(a),[hex(x) for x in starts if shape(x)==ss])
  x,=[x for x in starts if shape(x)==ss]
  if a==0x24410:
   assert val(x+16)==0xfffff and val(x+32)==8192
   rec=val(x+3)+504
   print('record',hex(rec),[hex(i) for i in struct.unpack_from('<6I',d,rec+28)])
  if a==0x2445c:
   print('mask',hex(val(x+80)),ops[x+164])
  if a in (0x24a4c,0x24afc):
   seq=list(ops)
   for i,pc in enumerate(seq):
    if ops[pc]==f'call8 0x{x:08x}':
     prev=next((ops[k] for k in reversed(seq[i-10:i]) if ops[k].startswith(('call','movi.n a10,','mov.n a10,'))),None)
     print('call',hex(pc),prev)
  if a==0x24afc:
   var,=[pc for pc in ops if ops[pc]==f'call8 0x{x:08x}' and ops.get(pc-2)=='mov.n a10, a2']
   entry=var-24
   assert ops[entry]=='entry a1, 0x30'
   raw=[]
   for i,c in enumerate(d[:-2]):
    if c&15!=5 and c&63!=6:continue
    delta=((int.from_bytes(d[i:i+3],'little')>>6)^131072)-131072
    target=(i&~3)+4+4*delta if c&15==5 else i+4+delta
    if target==entry:raw.append(i)
   pairs=[]
   for pc in raw:
    assert ops.get(pc)==f'call8 0x{entry:08x}',hex(pc)
    args=[ops[z] for z in seq[seq.index(pc)-3:seq.index(pc)]]
    pair=tuple(int(next(s for s in args if s.startswith(f'movi.n a{reg},')).split()[-1],16) for reg in (10,11))
    pairs.append(pair)
   print('selector wrapper',hex(entry),'raw sites',list(map(hex,raw)),'pairs',pairs,'pointer',d.find(struct.pack('<I',entry)))
   assert d.find(struct.pack('<I',entry))==-1
   assert sorted(pairs)==[(1,10),(2,14),(3,15),(4,17)]+([(7,25)] if p.name.startswith('bc') else [])
   tbl=val(entry+27)
   print('descriptor',hex(tbl),[(j,hex(tbl+28*j+126),d[tbl+28*j+126:tbl+28*j+128].hex()) for j in [10,14,15,17,25]])
   print('indices',[(j,d[tbl+28*j+124]) for j in [10,14,15,17,25]])
   print('25 neighborhood',d[tbl+28*25+112:tbl+28*25+140].hex())
   assert all(d[tbl+28*j+124]==v for v,j in pairs+[(7,25)])
   if p.name.startswith('bc'): reference=d[tbl+812:tbl+840]
   assert d[tbl+812:tbl+840]==reference
