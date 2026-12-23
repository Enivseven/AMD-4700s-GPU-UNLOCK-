"""Offline branch replay with indexed reads intercepted."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
import struct
bc=int(Path('logs/brand-read.txt').read_text().splitlines()[0].split()[-1],16).to_bytes(4,'little')
label=Path('logs/ssd-evidence/matched-512m-board-journals.txt').read_text().splitlines()[0].split(' ',1)[1].encode()
assert b'4700S' in label
print('BC OS',bc,'4700S inferred',label[16:20])
n=0
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')):
 if '4800S' in str(p):continue
 d=p.read_bytes()
 a=d.index(b'=1M30')
 end=a+7+d[a+6]
 assert b'\xb9\x03\0\0\x80' in d[a-96:a]
 target=d.index(bytes.fromhex('81cbb800000083e5fc'))-0x29
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(0,0x20000)
 u.mem_write(0,d)
 def intercept(u,pc,size,_):
  if pc!=target:return
  out=u.reg_read(UC_X86_REG_R9)
  reads.append((u.reg_read(UC_X86_REG_R8),out))
  u.mem_write(out,b'\xff'*4)
  sp=u.reg_read(UC_X86_REG_RSP)
  u.reg_write(UC_X86_REG_RSP,sp+8)
  u.reg_write(UC_X86_REG_RIP,int.from_bytes(u.mem_read(sp,8),'little'))
 u.hook_add(UC_HOOK_CODE,intercept)
 for word in (b'1M30',b'2M30',b'2M19',b'2M33',b'2M20',b'    ',bc,label[16:20]):
  reads=[]
  u.reg_write(UC_X86_REG_RSP,0x18000)
  u.reg_write(UC_X86_REG_EAX,int.from_bytes(word,'little'))
  u.emu_start(a,end,count=60)
  assert u.reg_read(UC_X86_REG_RIP)==end
  assert [r for r,o in reads]==([0x5d5b8,0x5d5bc] if word in (b'2M33',b'2M20') else [])
  assert len(set(o for r,o in reads))<=1
  n+=1
 print(p.parts[2],hex(a),hex(end),'2M33 and 2M20 only, same output slot')
assert n==144
print(n,'passed')
