"""Replay archived AmdSetup records through native PEI slot gate. Stop before dispatch."""
from pathlib import Path
import struct,hashlib
from unicorn import *
from unicorn.x86_const import *
root=Path('extracted/uefi')
count=0
for p in sorted(root.glob('*.dump/**/*AmdFabricAriPei/*image section/body.bin')):
 d=p.read_bytes()
 if len(d)<0x160d4:continue
 base=struct.unpack_from('<Q',d,16)[0]+struct.unpack_from('<H',d,6)[0]-40
 assert struct.unpack_from('<I',d,0x15ec1)[0]==base+0x160b8
 jumps=[x-base for x in struct.unpack_from('<7I',d,0x160b8)]
 assert 0x16075 in jumps
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(base&~4095,0x30000);u.mem_write(base,d)
 u.mem_map(0x10000,0x30000)
 def run(pc):
  u.mem_write(0x30000,struct.pack('<III',0x10000,0x20000,0))
  u.reg_write(UC_X86_REG_ESP,0x30000)
  u.emu_start(base+pc,0x10000,count=30000)
  assert u.reg_read(UC_X86_REG_EIP)==0x10000
 def stop(u,a,n,_): raise ValueError('dispatch reached')
 u.hook_add(UC_HOOK_CODE,stop,begin=base+0x15e98,end=base+0x15e98)
 u.mem_write(0x20000,b'\xcc'*0x8b5)
 run(0x3a28)
 records=[('fallback',bytes(u.mem_read(0x20000,0x8b5)))]
 for f in p.parents[len(p.parts)-4].glob('**/* AmdSetup/body.bin'):
  records.append(('NVAR',f.read_bytes()))
 for k,b in records:
  assert len(b)==0x8b5
  gates=b[0x789::0x32]
  print(p.parts[2],k,hashlib.sha256(b).hexdigest(),gates.hex(),jumps.index(0x16075))
  assert gates==bytes(6)
  u.mem_write(0x20000,b)
  run(0x14c58)
  count+=1
 test=bytearray(0x8b5); test[0x789]=1
 u.mem_write(0x20000,bytes(test))
 try:run(0x14c58)
 except ValueError as exc:assert str(exc)=="dispatch reached"
 else:raise AssertionError("control missed")
print(count)
assert count==18
