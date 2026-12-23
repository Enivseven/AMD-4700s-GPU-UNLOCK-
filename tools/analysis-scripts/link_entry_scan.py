"""Offline screen for direct edges and short computed entry addresses."""
from pathlib import Path
import struct
for p,targets in [(next(Path('extracted/smu/body').glob('*0x8_0.58.7.1*')),[0x200f8,0x2021c]),(Path('extracted/smu/comparison/robin3.body.bin'),[0x1ff18,0x2003c]),(Path('extracted/smu/comparison/prox4800.body.bin'),[0x27e58,0x27f80])]:
 d=p.read_bytes()
 assert all(d[a]==0x36 for a in targets)
 direct=[];computed=[];near=0
 for i in range(len(d)-2):
  b=d[i]
  if b&15==5 or b&63==6:
   rel=int.from_bytes(d[i:i+3],'little',signed=True)>>6
   dest=(i&~3)+4+4*rel if b&15==5 else i+4+rel
   if dest in targets:direct.append((hex(i),hex(dest),'call'+str((b>>4&3)*4) if b&15==5 else 'j'))
  if b&15!=1:continue
  t=((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536)
  if t<0:continue
  base=struct.unpack_from('<I',d,t)[0]
  if min(abs(base-x) for x in targets)>0x8080:continue
  near+=1
  candidates=[(base,b>>4,[])]
  for k in range(i+3,min(i+96,len(d)-2)):
   if d[k]&15!=2 or d[k+1]>>4 not in (12,13):continue
   for v,r,path in candidates[:]:
    if len(path)>=2 or d[k+1]&15!=r:continue
    dest=v+struct.unpack_from('b',d,k+2)[0]*(256 if d[k+1]>>4==13 else 1)
    candidates.append((dest,d[k]>>4,path+[hex(k)]))
    if dest in targets:computed.append((hex(i),hex(base),path+[hex(k)],hex(dest)))
 print(p.name,'targets',list(map(hex,targets)),'direct',direct,'near literals',near,'computed',computed,'words',[d.count(struct.pack('<I',a)) for a in targets])
 if len(targets)==2 and targets[-1]==0x27f80:
  assert d[0x27e53:0x27e55]==d[0x27f78:0x27f7a]==bytes.fromhex('1df0')
  assert sum(x[1]=='0x27f80' for x in direct)==4
 else:assert any(x[1]==hex(targets[0]) for x in direct)
 if targets[0]==0x200f8:
  ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in Path('logs/xtensa/bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
  assert ops[0x2b8d9]==(3,'call8 0x00000ffc') and 0x2b8db not in ops
  print('0x2b8db overlaps',ops[0x2b8d9])
