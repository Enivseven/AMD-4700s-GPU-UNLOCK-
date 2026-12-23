"""Look for aligned targets at every byte, including gaps in Ghidra coverage."""
import json,struct
from pathlib import Path
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(q.read_text());d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 h=j['queues'][2]['entries'][4]['handler'];reader=h+220
 assert ops[reader+12]=='l32i.n a3, a3, 0x8'
 def word(i):return struct.unpack_from('<I',d,i)[0]
 base=word(int(ops[reader+3].split(', ')[1],0))
 print(q.stem,hex(reader),hex(base))
 for i in range(len(d)-3):
  v=word(i)
  if i%4==0 and v==reader:print('reader pointer',hex(i))
  if v&15==5 and (i&~3)+4+4*(((v>>6)&262143)-(262144 if v&0x800000 else 0))==reader:
   print('call',hex(i),ops.get(i,'unknown'),ops.get(i-2,ops.get(i-3,'unknown')),ops.get(i+3,'unknown'))
  if v&15==1:
   l=((i+3)&~3)+4*(((v>>8)&65535)-65536)
   if l>=0 and word(l) in (base,base+4,base+8,base+12,base+40,base+296,0x3010f14):
    if not h-312<=i<reader+28:print('outside',hex(i),hex(word(l)),ops.get(i,'unknown'))
