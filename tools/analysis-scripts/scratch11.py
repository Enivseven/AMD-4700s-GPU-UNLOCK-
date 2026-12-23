from pathlib import Path
import re,subprocess,sys
d=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
w=lambda i:int.from_bytes(d[i:i+2],'little')
m=w(w(72)+30)
for t in range((w(m)-4)//2):
 a=w(m+4+t*2)
 if not a:continue
 r=subprocess.run([sys.executable,'scripts/atom16_cfg.py',str(t)],text=True,capture_output=True)
 if r.returncode:print('unsupported',t,r.stderr.splitlines()[-1],d[a:a+w(a)].count(b'\x57\0'));continue
 for line in r.stdout.splitlines():
  pc,op,arg,raw,_=line.split()
  b=bytes.fromhex(raw)
  if b'\x57\0' in b or op=='setregblock':print('candidate',t,pc,op,arg,raw)
 print('decoded',t,len(r.stdout.splitlines()))
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for p in Path("extracted/psp/abl-all-full").glob('*abl4.bin'):
 b=p.read_bytes()
 for a in range(0,len(b)-4,4):
  if b[a+2:a+4]!=bytes.fromhex('1210') or b[a+1]>=4:continue
  print(p.name,hex(a),b[a:a+4][::-1].hex())
  for i in range(max(a-4100,0),a,2):
   if b[i+1] not in [0xf8,0x48,0x49,0x4a,0x4b,0x4c,0x4d,0x4e,0x4f]:continue
   ins=next(md.disasm(b[i:i+4],i),None)
   if not ins or not ins.mnemonic.startswith('ldr') or '[pc, #' not in ins.op_str:continue
   if ((i+4)&~3)+int(ins.op_str.split('#')[1].split(']')[0],0)!=a:continue
   for x in md.disasm(b[i:i+36],i):print(hex(x.address),x.mnemonic,x.op_str)
