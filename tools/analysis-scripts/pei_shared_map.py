"""Pass native ABL3-derived HOB through GFX PEI and the two memory consumers."""
from abl3_native_order import native,build,M
from pei_dxe_order import early,replay,prior,target,root,pack,unpack,Uc,UC_ARCH_X86,UC_MODE_32
from unicorn import UC_HOOK_CODE
from unicorn.x86_const import *
from pathlib import Path
def gfx(d,rows,gate):
    start=d.index(bytes.fromhex('837f0802'))
    end=d.index(bytes.fromhex('837c242000'),start)
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0x10000,0x50000)
    u.mem_write(0x10000,d)
    u.reg_write(UC_X86_REG_ESP,0x30000)
    u.reg_write(UC_X86_REG_EDI,0x40008)
    u.mem_write(0x30028,pack('<I',0x40100))
    u.mem_write(0x40112,pack('<I',len(rows)))
    u.mem_write(0x40000,b''.join(pack('<QQII',*r) for r in rows))
    seen=[]
    def hook(u,a,n,_):
        op=bytes(u.mem_read(a,n))
        if op[0]==232 or op==b'\xff\x50\x04':
            if op[0]!=232:
                seen.append(unpack('<I',u.mem_read(u.reg_read(UC_X86_REG_ESP),4))[0])
                u.reg_write(UC_X86_REG_EAX,gate)
            u.reg_write(UC_X86_REG_EIP,a+n)
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(0x10000+start,0x10000+end,count=2000)
    assert len(seen)==1 and u.reg_read(UC_X86_REG_EIP)==0x10000+end
    return seen[0],[unpack('<QQII',u.mem_read(0x40000+i*24,24))[:3] for i in range(len(rows))]
paths=sorted(Path('disassembly').glob('*/AmdNbioGfxARIPei-*.0.bin'))
cases=[(p.parent.name,p.read_bytes()) for p in paths]
cases+= [(f,(root/f).read_bytes()[0xe2a238:0xe2a238+6720]) for f in ('board-stock.bin','read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM')]
for high,size,off in [(0,512,0xd571),(1,512,0xd32c),(1,256,0xd3ad)]:
    want=(root/'NOW1.ROM').read_bytes()[off+10:off+50]
    rows=build(native(high,size),18432)
    for name,d in cases:
        for gate in (0,1):
            token,seq=gfx(d,rows,gate)
            keep=bool(gate or name in ('read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM'))
            low,(length,base)=early(seq)
            out=replay(seq,prior if high==0 else target)
            assert (out==want)==keep and out[:24]==want[:24]
            assert low==(2048 if high else 224)*M
            assert length==(size*M if keep else 0)
            print(name,hex(token),high,size,gate,low//M,base//M,length//M,out==want)
