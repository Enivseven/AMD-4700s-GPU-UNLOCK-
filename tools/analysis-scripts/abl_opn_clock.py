"""Replay only ABL1 clock policy with synthetic name field and no physical access."""
import struct,zlib,collections
from pathlib import Path
from unicorn import *
from unicorn.arm_const import *
seen=set()
for f in sorted(Path('extracted/psp').glob('*/ABL1*')):
 b=zlib.decompress(f.read_bytes()[256:])
 a=b.index(b'ABL OPN GFX Clock Value Limit')-1
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0,0x60000);u.mem_write(0,b)
 u.mem_write(0x30000,struct.pack('<II',0x31000,0x32000))
 u.mem_write(0x31028,struct.pack('<I',0x33000))
 u.reg_write(UC_ARM_REG_R4,0x30000)
 u.reg_write(UC_ARM_REG_SP,0x40000)
 def read():return int.from_bytes(u.mem_read(0x32030,2),'little')
 if '4700s' not in f.parent.name:
  start=a-0x126
  u.emu_start(start|1,start+0x1e,count=15)
  assert read()==2000 and u.reg_read(UC_ARM_REG_PC)==start+(0x120 if "4700s" in f.parent.name else 0x1e)
  print(f.parent.name,'fixed',read())
  continue
 start=a-0x2ac
 assert b[start:start+2]==bytes.fromhex('2368')
 assert struct.unpack_from("<I",b,a-0x60)[0]==0x840f70
 assert struct.unpack_from('<I',b,a-0x5c)[0]==0x5d79c
 u.mem_write(0x3379c,b'\x70\x0f\x84\x00')
 u.emu_start(start|1,start+0x120,count=25)
 assert read()==2000 and u.reg_read(UC_ARM_REG_PC)==start+(0x120 if "4700s" in f.parent.name else 0x1e)
 print(f.parent.name,'special',read())
 key=b[start+0x40:start+0x120]
 if key in seen:continue
 seen.add(key)
 bins=collections.defaultdict(list)
 for hi in range(128):
  for lo in range(128):
   u.mem_write(0x40000,struct.pack('<I',lo+(hi<<8)))
   u.reg_write(UC_ARM_REG_R7,2000);u.reg_write(UC_ARM_REG_R8,65535)
   u.reg_write(UC_ARM_REG_R5,1750)
   u.emu_start((start+0x40)|1,start+0x120,count=80)
   assert u.reg_read(UC_ARM_REG_PC)==start+0x120
   bins[read()].append(chr(hi)+chr(lo))
 for k,v in bins.items():print(k,len(v),v if len(v)<40 else 'remaining')
