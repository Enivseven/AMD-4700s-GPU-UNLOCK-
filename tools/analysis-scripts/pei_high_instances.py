"""Cross-stage emulator, no host firmware or hardware services."""
from abl3_native_order import native,build,M
from pei_dxe_order import raw,guid,root,pack,unpack,Uc,UC_ARCH_X86,UC_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import *
cpu=next(root.glob('**/6 CpuPei/*image section/body.bin')).read_bytes()
assert cpu[0x1d78:0x1d88]==raw[0x950:0x960]
def publish(rows):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x9e0e000,0x20000)
    u.mem_write(0x9e0e7ec,cpu)
    u.mem_write(0x9e130b0,raw)
    h,sp,B=0x9e19000,0x9e1b000,0x9e20000
    u.mem_write(h,pack('<HHI',4,0x30+24*len(rows),0)+guid+bytes(18)+pack('<I',len(rows))+b''.join(pack('<QQII',*x) for x in rows))
    u.mem_write(B,pack('<I',B))
    for k in (0x4c,0x18,0x20,0x34):
        u.mem_write(B+k,pack('<I',B+256+k))
        u.mem_write(B+256+k,b'\xc3')
    pool=[];published=[];requested=[];hobs=[]
    def hook(u,a,n,_):
        def read(p):return unpack('<I',u.mem_read(p,4))[0]
        def arg(i):return read(u.reg_read(UC_X86_REG_ESP)+4*i)
        k=a-B-256
        if k==0x4c:
            pool.append(B+512+64*len(pool))
            u.mem_write(arg(3),pack('<I',pool[-1]))
        elif k==0x18:
            assert read(arg(2)+4)==0x9e13a00
            published.append(read(arg(2)+8))
        elif k==0x20:
            assert arg(2)==0x9e10564
            requested.append(arg(3))
            u.mem_write(arg(5),pack('<I',published[arg(3)]))
        elif k==0x34:
            assert (arg(2),arg(3))==(3,48)
            hobs.append(B+4096+64*len(hobs))
            u.mem_write(arg(4),pack('<I',hobs[-1]))
        else:raise AssertionError(k)
        u.reg_write(UC_X86_REG_EAX,0)
    u.hook_add(UC_HOOK_CODE,hook,begin=B+256,end=B+335)
    for r,v in [(UC_X86_REG_EDX,h),(UC_X86_REG_ESP,sp),(UC_X86_REG_ESI,B),(UC_X86_REG_EDI,B)]:
        u.reg_write(r,v)
    for start,end in [(0x9e13380,0x9e13444),(0x9e0ed32,0x9e0eda3)]:
        u.reg_write(UC_X86_REG_EBX,0)
        u.reg_write(UC_X86_REG_EDI,B)
        u.emu_start(start,end,count=2000)
        assert u.reg_read(UC_X86_REG_EIP)==end
    def pairs(ptrs):return [tuple(x//M for x in unpack('<QQ',u.mem_read(p,16))) for p in ptrs]
    return pairs(published),requested,pairs([p+32 for p in hobs])
for high,size in [(0,512),(1,512),(1,256)]:
    rows=build(native(high,size),18432)
    for seq in [rows,rows[::-1]]:
        ps,idx,hs=publish(seq)
        print(high,size,ps,idx,hs)
        assert idx==[0] and hs==ps[:1]
for name in ['read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM']:
    assert (root/name).read_bytes().count(cpu)==1
journal=(root.parent/'logs/ssd-evidence/matched-512m-board-journals.txt').read_text().splitlines()
assert '4700S' in journal[0] and '0x0000000100000000-0x000000044fffffff' in journal[1]
assert publish(build(native(1,512),18432))[2]==[(4096,13568)]
print('CpuPei present in four snapshots. 512 high first resource matches archived E820 interval.')
