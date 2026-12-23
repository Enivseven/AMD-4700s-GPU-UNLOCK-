"""Enumerate direct word displacement bases and raw Xtensa literal references offline."""
from pathlib import Path
import struct
target=set(range(0x1133114,0x1133128,4))
snap=Path('logs/xtensa/p5-snapshot.txt').read_text().splitlines()[1:]
rows=[list(map(lambda x:int(x,16),l.split())) for l in snap]
pairs=[r for r in rows if r[1] in target]
assert len(pairs)==5 and all(r[1]==r[4] and r[7]==0 for r in pairs)
for p in sorted(Path('extracted/smu/body').glob('*.body.bin')):
 d=p.read_bytes()
 # L32I / S32I unsigned imm8 scaled by four. Narrow forms subsumed.
 bases={i:v for i in range(0,len(d)-3,4) if (v:=struct.unpack_from('<I',d,i)[0])%4==0 and min(target)-1020<=v<=max(target)}
 refs=[]
 for pc in range(len(d)-2):
  if d[pc]&15!=1:continue
  addr=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  if addr in bases:refs.append((hex(pc),hex(addr),d[pc]>>4))
 print(p.name,len(d),[(hex(i),hex(v)) for i,v in bases.items()],refs)
 if '0x8_0.58.7.1' in p.name:
  assert bases=={0x17fc4:0x1132e00}
  assert len(refs)==3
  ops={int(a,16):(int(n),s) for a,n,s in (l.split("\t",2) for l in Path("logs/xtensa/bc250-smu0587-body.instructions.tsv").read_text().splitlines()[1:])}
  assert [int(a,16) for a,_,_ in refs if int(a,16) in ops]==[0x2a446,0x2a6f5]
  assert refs[-1][0]=="0x31b02" and ops[0x31b00]==(3,"l32i a9, a10, 0x204")
  for r in pairs:
   for pc,base,opc in [(r[2],2,2),(r[6],12,6)]:
    ins=d[pc:pc+3]
    assert ins[0]&15==2 and ins[1]==(opc<<4|base) and bases[0x17fc4]+4*ins[2]==r[1]
    print(hex(pc),ins.hex(),'read' if opc==2 else 'write',hex(r[1]))
