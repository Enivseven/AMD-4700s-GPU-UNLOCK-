"""Execute archived PEI provider with synthetic APOB and allocation services."""
from hob_producer import build,M,raw
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from uuid import UUID
te,=Path('recovery-dec06').glob('**/*AmdMemAm4Pei/*image section/body.bin')
image=te.read_bytes()
assert raw[0x14a8:0x14b8]==image[0x1008:0x1018]
print(UUID(bytes_le=image[0x1008:0x1018]))
def provide(rows,top):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x9e27000,0x10000)
    u.mem_write(0x9e27438,image)
    B=0x9e2a000
    u.mem_write(B,pack('<I',B))
    u.mem_write(B+0x4c,pack('<I',B+0x100))
    sp=B+0x6000
    u.mem_write(sp,pack('<5I',B+0x200,B,B+8,B+12,B+20))
    u.reg_write(UC_X86_REG_ESP,sp)
    payload=b''.join(pack('<QQII',a*M,b*M,t,0) for a,b,t in rows)
    u.mem_write(B+0x1030,pack('<QII',top*M,len(rows),0)+payload)
    def hook(u,a,n,_):
        def arg(i):return unpack('<I',u.mem_read(u.reg_read(UC_X86_REG_ESP)+4*i,4))[0]
        if a==0x9e27a56:
            assert arg(1)==arg(2)==9
            u.mem_write(u.reg_read(UC_X86_REG_EBX),pack('<I',B+0x1000))
        elif a==B+0x100:
            assert arg(2)==0x130+24*(len(rows)-1)
            u.mem_write(arg(3),pack('<I',B+0x2000))
        else:return
        u.reg_write(UC_X86_REG_EAX,0)
    for a in [0x9e27a56,B+0x100]:u.mem_write(a,b'\xc3')
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(0x9e274ee,B+0x200,count=10000)
    assert u.reg_read(UC_X86_REG_EIP)==B+0x200 and not u.reg_read(UC_X86_REG_EAX)
    count,end,ptr=unpack('<IQI',u.mem_read(B+8,16))
    assert count==len(rows) and end==top*M and u.mem_read(ptr,count*24)==payload
    return [(x//M,y//M,t) for x,y,t,_ in (unpack('<QQII',u.mem_read(ptr+24*i,24)) for i in range(count))],end//M
for x in [[(1296,512,0),(1808,16,2),(2048,2048,1)],[(2048,2048,1),(17920,256,0),(18176,16,2)]]:
    for seq in [x,x[::-1]]:
        assert provide(seq,18419)==(seq,18419)
        print('preserved',seq)
from pei_dxe_order import early,replay,prior,target
for base,size,want in [(1296,512,target),(17920,256,prior),(17664,512,Path('recovery-dec06/NOW1.ROM').read_bytes()[0xd336:0xd35e])]:
    reservations=sorted([(2048,2048,1),(base,size,0),(base+size,16,2)])
    out=[x[:3] for x in build(*provide(reservations,18419))]
    result=replay(out,prior if want!=prior else target)
    print(base,size,early(out),result==want)
    assert result==want
