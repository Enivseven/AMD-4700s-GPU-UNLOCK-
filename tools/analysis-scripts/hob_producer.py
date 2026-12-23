"""Offline stock memory HOB producer using synthetic reservation descriptors."""
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32
from unicorn.x86_const import UC_X86_REG_ESP,UC_X86_REG_EIP
M=1<<20
te,=Path('recovery-dec06').glob('**/*AmdMemoryHobInfoPeim/*image section/body.bin')
raw=te.read_bytes()
def build(records,top):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x9e46000,0x10000)
    u.mem_write(0x9e4671c,raw)
    u.mem_write(0x9e47180,b'\xc3')
    sp=0x9e4b000
    u.reg_write(UC_X86_REG_ESP,sp)
    u.mem_write(sp+32,pack('<II',sp+4096,len(records)))
    u.mem_write(sp+48,pack('<Q',top*M))
    u.mem_write(sp+4096,b''.join(pack('<QQII',a*M,b*M,t,0) for a,b,t in records))
    u.emu_start(0x9e4683b,0x9e46fcb,count=5000)
    assert u.reg_read(UC_X86_REG_EIP)==0x9e46fcb
    count,=unpack('<I',u.mem_read(sp+0x4a,4))
    return [unpack('<QQII',u.mem_read(sp+0x4e+i*24,24)) for i in range(count)]
if __name__=='__main__':
    for t in range(4):
        print(t,[(a//M,b//M,c) for a,b,c,_ in build([(1296,512,t)],2032)])
    from pei_dxe_order import early,replay,prior,target
    for gap in (1,2,3):
        for hole in (1,2,3):
            order=[x[:3] for x in build([(1296,512,0),(1808,16,gap),(2048,2048,hole)],18419)]
            assert early(order)==(224*M,(512*M,1296*M))
            assert replay(order,prior)==target
            print('match',gap,hole,[(a//M,b//M,c) for a,b,c in order])
