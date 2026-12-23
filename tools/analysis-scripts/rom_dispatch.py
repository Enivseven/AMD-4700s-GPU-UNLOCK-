from pathlib import Path
from uuid import UUID
ids=['7b9a0a12-42f8-4d4c-82b6-32f0ca1953f4','9bec7109-6d7a-413a-8e4b-019ced0503e1','a0327fe0-1fda-4e5b-905d-b510c45a61d0','f1004391-be0f-40f0-94a6-7c45154c9114','8576db26-eb30-4a4b-b657-fc72b678ada8','dfd5316f-e5c0-4e61-8bc6-3876ec6c2083']
for glob in ['Robin5*.dump','4700s-c03*.dump']:
 for p in next(Path('extracted/uefi').glob(glob)).rglob('body.bin'):
  if any(p.parent.glob('*/*bin')):continue
  d=p.read_bytes()
  hits=[(i[:8],hex(d.index(UUID(i).bytes_le))) for i in ids if UUID(i).bytes_le in d]
  if hits:print(glob,p.parts[-4:],hits)
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64
from unicorn.x86_const import UC_X86_REG_RSP,UC_X86_REG_RCX,UC_X86_REG_RDX,UC_X86_REG_R8,UC_X86_REG_RIP,UC_X86_REG_AL
from hashlib import sha256
import re
def match(d,pc,dev,rom):
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(0x100000,0x40000)
 u.mem_write(0x100000,d)
 u.mem_write(0x130000,(0x120000).to_bytes(8,'little'))
 for r,v in [(UC_X86_REG_RSP,0x130000),(UC_X86_REG_RCX,dev),(UC_X86_REG_RDX,0x1002),(UC_X86_REG_R8,rom)]:u.reg_write(r,v)
 u.emu_start(0x100000+pc,0x120000,count=10000)
 assert u.reg_read(UC_X86_REG_RIP)==0x120000
 return u.reg_read(UC_X86_REG_AL)
cache={}
for root in sorted(Path('extracted/uefi').glob('*.dump')):
 p=next(root.glob('**/*7B9A0A12*/*9BEC*/body.bin'),None)
 g=next(root.glob('**/*A0327FE0*/**/*DFD5316F*/body.bin'),None)
 if not p or not g:
  print('no pair',root.name);continue
 d=p.read_bytes()
 assert d[:8]==b'$PCIDATA'
 rows=[d[32+i*345:32+(i+1)*345] for i in range(int.from_bytes(d[24:28],'little'))]
 def slots(j):return [i for i,r in enumerate(rows) if r[69:101]==UUID(ids[2]).bytes_le+UUID(ids[j]).bytes_le]
 b=g.read_bytes()
 digest=sha256(b).hexdigest()
 print(root.name,len(rows),slots(3),slots(5),digest[:10])
 if digest in cache:continue
 cache[digest]=1
 print(re.findall('AMD GOP X64[^\0]+',b.decode('utf-16le',errors='ignore')))
 sig=bytes.fromhex('488bc44889580848897018574883ec30be02100000')
 if sig not in b:print('unknown matcher');continue
 pc=b.index(sig)
 print(hex(pc),[(hex(dev),hex(rom),match(b,pc,dev,rom)) for dev in (0x13fd,0x13fe,0xffff) for rom in (0,0x13fd,0x13fe)])
 import struct
 off,marker={0x7170:(0x9f8,0xb8a),0x4fe0:(0x4d0,0x4fa)}[pc]
 assert b[marker:marker+4]==bytes.fromhex('efbeadde')
 while b[off]:
  x,y,lo,hi=struct.unpack_from('<BBHH',b,off)
  print('ID range',hex(off),x,y,hex(lo),hex(hi))
  if lo:assert match(b,pc,lo,lo)==match(b,pc,hi,hi)==1
  off+=6
 assert match(b,pc,0x13fd,0x13fe)==int(pc==0x4fe0)
rom=next(Path('extracted/atom-embedded').glob('*.rom')).read_bytes()
w=lambda a:int.from_bytes(rom[a:a+2],'little')
print('ROM field',hex(w(w(0x48)+14)),rom[w(w(0x48)+14):][:4].hex())
