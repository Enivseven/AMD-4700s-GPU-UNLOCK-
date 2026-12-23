"""Look for near literal-based status reads even outside decoded function lists."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json'))+sorted(Path('extracted/smu/comparison').glob('*.body.bin')):
 d=(Path(json.loads(p.read_text())['file']) if p.suffix=='.json' else p).read_bytes()
 seen=[]
 for i in range(len(d)-3):
  if d[i]&15!=1:continue
  t=((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536)
  if t<0:continue
  base=struct.unpack_from('<I',d,t)[0]
  if not 0x1107c0c<=base<=0x110801c:continue
  for k in range(i+3,min(i+100,len(d)-2)):
   if d[k]&15!=2 or d[k+1]!=(0x20|(d[i]>>4)):continue
   addr=base+4*d[k+2]
   if addr in (0x1108008,0x110801c):seen.append((hex(i),hex(k),hex(addr)))
 print(p.stem,seen)
 for start in sorted({int(x,16) for x,_,_ in seen}):
  offsets=[int(k,16)-start for x,k,_ in seen if int(x,16)==start]
  assert offsets in ([9,23],[9,43,82])
  n=26 if len(offsets)==2 else 97
  code=bytearray(d[start:start+n])
  for j in ([0,3] if n==26 else [0,3,22,72,85]):
   pc=start+j
   assert d[pc]&15==1,(hex(pc),hex(d[pc]))
   ptr=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
   code[j+1:j+3]=bytes(2)
   code.extend(d[ptr:ptr+4])
  key='shape'+str(n)
  print(n,globals().setdefault(key,code)==code)
