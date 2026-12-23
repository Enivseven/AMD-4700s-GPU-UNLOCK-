"""Compare indirect reader, serialized instance IDs and direct CALL8 arguments."""
from pathlib import Path
import struct,json,collections
def word(d,a):return struct.unpack_from('<I',d,a)[0]
def calls(d,t):
 for i in range(len(d)-2):
  if d[i]&63!=37:continue
  off=int.from_bytes(d[i:i+3],'little',signed=True)>>6
  if (i&~3)+4+4*off==t:yield i
def norm(d,ops,a,b):
 out=[]
 for pc,op in ops.items():
  if not a<=pc<b:continue
  if op.startswith('l32r '):
   pos=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
   assert pos==int(op.split()[-1],16)
   out.append((d[pc],word(d,pos)))
  else:out.append(d[pc:pc+sizes[pc]])
 return out
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={};sizes={}
 for line in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:]:
  a,n,s=line.split('\t',2);ops[int(a,16)]=s;sizes[int(a,16)]=int(n)
 t,=[pc for pc in ops if d[pc:pc+3]==bytes.fromhex('364100') and ops.get(pc+3,'').startswith('l32r a6, ') and word(d,int(ops[pc+3].split()[-1],16))==0x1c1ce00 and ops.get(pc+6)=='movi.n a7, 0xfe']
 body=norm(d,ops,t,t+150)
 if p.name.startswith('bc'):ref=body
 assert ref==body and len(body)==51
 assert list(struct.unpack_from('<21I',d,0x15150))==[32,33,*range(16,32),39,54,55]
 counts=collections.Counter()
 for pc in calls(d,t):
  assert ops[pc]==f'call8 0x{t:08x}'
  def arg(r):
   return next(int(ops[j].split()[-1],16) for j in range(pc-1,pc-14,-1) if ops.get(j,'').startswith(('movi.n '+r+',','movi '+r+',')))
  counts[arg('a11'),arg('a12')]+=1
 print(p.name,hex(t),len(body),[(hex(f),hex(o),n) for (f,o),n in counts.items()])
