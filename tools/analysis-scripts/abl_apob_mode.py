"""Replay only the ABL4 record stores with synthetic caller context."""
from pathlib import Path
from struct import pack,unpack_from
from uuid import UUID
from hashlib import sha256
import zlib,re
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
root=Path('extracted/psp')
sig=(root/'abl-all-full/4700s-c0a-abl4.bin').read_bytes()[0xfcb8:0xfcf8]
seen=set()
for f in sorted(root.glob('*/ABL4~*')):
 d=zlib.decompress(f.read_bytes()[256:])
 assert d.count(sig)==1
 pos=d.index(sig)
 h=sha256(d).hexdigest()
 print(f.parent.name,h,hex(pos))
 if h in seen:continue
 seen.add(h)
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
 u.mem_map(0x10000,0x60000)
 u.mem_write(0x10000,d)
 u.reg_write(UC_ARM_REG_R4,0x40000)
 u.reg_write(UC_ARM_REG_SP,0x50000)
 u.mem_write(0x40028,pack('<I',0x41000))
 u.mem_write(0x50010,pack('<I',0x60000))
 for mode in (0,1,6,7,9,0x1234):
  for freq in (1750,1600):
   vals=(freq,0x3232,0x3434,0x3636,0x3838,mode)
   for off,x in zip((0x2c,0x30,0x734,0x788,0x78c,0x790),vals):
    u.mem_write(0x41000+off,pack('<I',0xabcd0000+x))
   u.mem_write(0x60044,b'\xff'*12)
   u.emu_start(0x10001+pos,0x10000+pos+len(sig),count=64)
   assert u.reg_read(UC_ARM_REG_PC)==0x10000+pos+len(sig)
   assert u.mem_read(0x60044,12)==pack('<6H',*vals)
print('distinct bodies',len(seen),'cases',len(seen)*12)
smu=next(Path('extracted/uefi').glob('4700s-c0a*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')).read_bytes()
print('DXE descriptor HOB',UUID(bytes_le=smu[0x5800:0x5810]))
for folder in ['ssd-evidence','physical-comparison-dec08']:
 files=[p for p in (Path('logs')/folder).rglob('*') if p.suffix in ('.txt','.log','.jsonl','.trace','.json')]
 hits=[p.name for p in files if re.search(rb'(?:APOB/PSP Boot Mode|AgesaBootMode|PSP Boot Mode)\s*[:=]\s*(?:0x)?[0-9]',p.read_bytes(),re.I)]
 print(folder,len(files),'literal boot mode hits',hits)
