"""Find the wait immediately before P5 VM invalidation and its direct users."""
from pathlib import Path
import struct
p=Path('extracted/smu/body')
ref=next(p.glob('*0x8_0.58.7.1*')).read_bytes()
files=sorted(p.glob('*body.bin'))+[Path('extracted/smu/comparison/prox4800.body.bin'),next(Path('extracted/psp').glob('*/SMU_OFFCHIP_FW~0x8*0.58.6.0'))]
for f in files:
 d=f.read_bytes() if f.name.endswith('.bin') else f.read_bytes()[256:256+len(ref)]
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(i):return word(((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536))
 sites=[i-6 for i in range(len(d)) if d.startswith(ref[0x20052:0x20077],i) and d[i-6:i-2]==ref[0x2004c:0x20050]]
 print(f.name, list(map(hex,sites)))
 for t in sites:
  refs=[]
  for i in range(len(d)-2):
   if d[i]&15!=5 and d[i]&63!=6:continue
   rel=int.from_bytes(d[i:i+3],'little',signed=True)>>6
   dest=(i&~3)+4+4*rel if d[i]&15==5 else i+4+rel
   if dest==t:refs.append(hex(i))
  print('wait',hex(lit(t+3)+0x20c),'refs',refs,'ptrs',d.count(struct.pack('<I',t)))
  if '0.46.' in f.name and '0x8_' in f.name:
   for a in [t+0xac,t+0xb4]:
    print('adjacent',hex(a),d[a:a+8].hex(),d.count(struct.pack('<I',a)))
  def call(i):
   assert d[i]&63==37
   return (i&~3)+4+4*(int.from_bytes(d[i:i+3],'little',signed=True)>>6)
  table=word(word(0xb88)+0x1fc+8)
  m=word(table+8*22);n=word(table+8*32)
  assert n==m+48 and call(m+10)==call(n+28) and call(m+25)==call(n+34)
  assert call(m+5)==call(n+5)==0xffc
  if '0.46.' in f.name:
   assert m==t+0xc0 and d[t+0xac:t+0xbb]==bytes.fromhex('3641000c121df000364100ad020c1b')
   assert call(t+0xbb)==0xfa8 and d[t+0xbe:t+0xc0]==bytes.fromhex('1df0')
  else:
   assert call(m-34)==t and call(m-31)==t+44
  print('gap after VM (aligned)',hex(m-t-172),'next handlers',hex(m),hex(n),'targets',hex(call(m+10)),hex(call(m+25)))
