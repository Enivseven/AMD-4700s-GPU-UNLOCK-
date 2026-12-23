"""Reproduce the map including native ABL3 MMIO reorder operations."""
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
d=Path('extracted/psp/abl-all-full/4700s-c0a-abl3.bin').read_bytes()
M=1<<20
def native(high,size):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    base,sp,mp=0x10000,0x50000,0x40000
    u.mem_map(base,0x60000)
    u.mem_write(base,d)
    u.mem_write(base+0x1be4,bytes.fromhex('7047'))
    for reg,val in [(UC_ARM_REG_R4,1),(UC_ARM_REG_R5,mp),(UC_ARM_REG_R9,0),(UC_ARM_REG_R10,4),(UC_ARM_REG_R11,18432*16),(UC_ARM_REG_SP,sp)]:
        u.reg_write(reg,val)
    def block(a,b):
        u.emu_start(base+a+1,base+b,count=5000)
        assert u.reg_read(UC_ARM_REG_PC)==base+b
    u.reg_write(UC_ARM_REG_R6,2)
    u.mem_write(sp+0x24,pack('<I',0x47000))
    block(0x6442,0x6476)
    for i in range(3):
        block(0x6476,0x64d4)
        block(0x6950,0x6966)
    assert unpack('<I',u.mem_read(sp+0x9c,4))[0]==208
    u.reg_write(UC_ARM_REG_R0,size*M)
    u.reg_write(UC_ARM_REG_R1,0)
    block(0x6a12,0x6a32)

    u.mem_write(sp+0xd8,pack('<I',0x8000))
    u.mem_write(sp+0xe7,pack('<BI',high,0xfff100))
    u.mem_write(sp+0x220,pack('<Q',size*M))
    u.mem_write(sp+0x244,pack('<I',0x80000001))
    block(0x6f04,0x6f98)
    u.mem_write(sp+0x23c,pack('<I',mp))
    block(0x6fb0,0x7002)
    assert unpack('<QI',u.mem_read(mp,12))==(18432*M,4)
    u.emu_start(base+0x7003,base+0x77a0,count=10000)
    assert u.reg_read(UC_ARM_REG_PC)==base+0x77a0
    return [(x//M,y//M,t) for x,y,t,_ in (unpack('<QQII',u.mem_read(mp+16+i*24,24)) for i in range(4))]
for h,s in [(0,512),(1,512),(1,256)]:
    print(h,s,native(h,s))
from hob_producer import build
from pei_dxe_order import early,replay,prior,target
for h,s in [(0,512),(1,256),(1,512)]:
    seq=native(h,s)
    for count in (3,4):
        rows=[v[:3] for v in build(seq[:count],18432)]
        b=replay(rows,prior if not h else target)
        expected=Path("recovery-dec06/NOW1.ROM").read_bytes()[0xd336:0xd35e] if h and s==512 else prior if h else target
        assert (b==expected)==(count==4)
        print(h,s,count,[(a//M,y//M,t) for a,y,t in rows],early(rows),b==expected)
