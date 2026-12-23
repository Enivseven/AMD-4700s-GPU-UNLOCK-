"""Feed the same simulated GUID HOB to both archived stock consumers."""
from nbdxe_meminfo import *
from unicorn import UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EDX,UC_X86_REG_ESP,UC_X86_REG_EIP
from uuid import UUID
te,=(root/'board-stock.bin.dump').glob('**/11 MemDetect/1 TE image section/body.bin')
raw=te.read_bytes()
guid=code[0x1b50:0x1b60]
assert raw[0x920:0x930]==guid
print('shared HOB',UUID(bytes_le=guid))
for name in ['read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM']:
    data=(root/name).read_bytes()
    print(name,'TE position',hex(data.find(raw)))
def early(order):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x9e13000,0x10000)
    u.mem_write(0x9e130b0,raw)
    # Stub only the high-memory publication call. Preserve stack cleanup.
    u.mem_write(0x9e13246,b'\xc3')
    h=0x9e19000
    sp=h+0x2000
    u.mem_write(h,pack('<HHI',4,0x30+24*len(order),0)+guid+bytes(18)+pack('<I',len(order))+b''.join(pack('<QQII',*x,0) for x in order))
    u.reg_write(UC_X86_REG_EDX,h)
    u.reg_write(UC_X86_REG_ESP,sp)
    u.emu_start(0x9e13380,0x9e13444,count=500)
    assert u.reg_read(UC_X86_REG_EIP)==0x9e13444
    return unpack('<I',u.mem_read(sp-4,4))[0],unpack('<QQ',u.mem_read(sp+40,16))
from collections import Counter
results=Counter()
for order in permutations(rows):
    low,(size,base)=early(order)
    out=replay(order,prior)
    start,length,_,_,gpu,n=unpack('<IIQQQQ',out)
    assert (low,base,size)==(length,gpu,n)
    results[low//M,start//M,out==target]+=1
print('selected MiB, start MiB, NOW match',results)
