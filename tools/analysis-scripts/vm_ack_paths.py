"""Offline relocated signature and direct references for paired invalidate waits."""
from pathlib import Path
import struct,re,hashlib
ref=next(Path('extracted/smu/body').glob('*0x8_0.58.7.1*')).read_bytes()
a=0x20078
ops={int(p,16):(int(n),s) for p,n,s in (l.split('\t') for l in Path('logs/xtensa/bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:]) if a<=int(p,16)<0x200f6}
assert sum(n for n,s in ops.values())==126
pat=b''.join(re.escape(ref[p:p+1])+b'..' if s.startswith('l32r ') else re.escape(ref[p:p+n]) for p,(n,s) in ops.items())
def literals(d,t):
 for p,(_,s) in ops.items():
  if s.startswith('l32r '):
   i=t+p-a
   yield struct.unpack_from('<I',d,((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536))[0]
assert list(literals(ref,a))==[0xfff8ffff,0xf80000,0xffff,0x110a200,0x1169a00]
for i,r in [(0x200bb,'a11'),(0x200f1,'a15')]:
 assert ops[i][1]==f'beq {r}, a4, 0x{i-11:08x}'
 assert ref[i+2]==241
seen=set()
for f in sorted(Path('extracted/psp').glob('*/SMU_OFFCHIP_FW~0x8*'))+sorted(Path('extracted/smu/body').glob('*.body.bin')):
 d=f.read_bytes() if f.name.endswith('.body.bin') else f.read_bytes()[256:256+len(ref)]
 if d in seen:continue
 seen.add(d)
 hits=[m.start() for m in re.finditer(pat,d,re.S)]
 if f.name.endswith("0.4D.D.0"):
  assert not hits and d==Path("extracted/smu/comparison/prox4800.body.bin").read_bytes()
  hits=[0x27ddc] # separate Ghidra decode, different operand offsets
  print("4800S separate variant, not signature match")
 print(f.name,hashlib.sha256(d).hexdigest()[:12],list(map(hex,hits)))
 for t in hits:
  v=list(literals(d,t))
  calls=[];jumps=[]
  for i in range(len(d)-2):
   if d[i]&15!=5 and d[i]&63!=6:continue
   rel=int.from_bytes(d[i:i+3],'little',signed=True)>>6
   if d[i]&15==5 and (i&~3)+4+4*rel==t:calls.append(hex(i))
   if d[i]&63==6 and i+4+rel==t:jumps.append(hex(i))
  print(' literals',*map(hex,v),'calls',calls,'jumps',jumps,'ptrs',d.count(struct.pack('<I',t)))
