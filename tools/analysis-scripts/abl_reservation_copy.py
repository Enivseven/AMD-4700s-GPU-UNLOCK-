"""Simulate the ABL4 A03A payload copy up to the APOB output call."""
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
root=Path('extracted/psp/abl-all-full')
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for k,i in [(3,0x6f98),(4,0x47a),(4,0x796a)]:
    d=(root/f'4700s-c0a-abl{k}.bin').read_bytes()
    for x in cs.disasm(d[i:i+(208 if k==3 or i==0x796a else 48)],i):print(k,hex(x.address),x.mnemonic,x.op_str)
for count in (1,3,9):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    u.mem_map(0x10000,0x60000)
    u.mem_write(0x10000,d)
    u.mem_write(0x10330,bytes.fromhex('00207047')) # synthetic socket/die 0
    sp=0x50000
    for reg,val in [(UC_ARM_REG_R4,0x30000),(UC_ARM_REG_SP,sp),(UC_ARM_REG_R10,64)]:
        u.reg_write(reg,val)
    payload=pack('<QII',18419<<20,count,0)+b''.join(pack('<QQII',a<<20,b<<20,t,0) for a,b,t in [(1296,512,0),(1808,16,1),(2048,2048,2)][:count])
    payload=payload.ljust(40+24*count,b'\0')
    u.mem_write(0x40000,payload)
    u.mem_write(sp+0x1c8,pack('<II',len(payload),0x40000))
    u.emu_start(0x10495,0x104ee,count=5000)
    assert u.reg_read(UC_ARM_REG_PC)==0x104ee
    header=unpack('<IIII',u.mem_read(sp,16))
    assert header==(9,9,0,304)
    assert u.mem_read(sp+0x30,len(payload))==payload
    print('count',count,'header',header,'unchanged bytes',len(payload))
