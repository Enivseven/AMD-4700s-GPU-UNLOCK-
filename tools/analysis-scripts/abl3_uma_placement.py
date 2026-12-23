"""Replay the native ARM address calculation. No hardware accesses."""
from pathlib import Path
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
root=Path('extracted/psp/abl-all-full')
ref=(root/'4700s-c0a-abl3.bin').read_bytes()
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
M=1<<20
def run(d,high,size,alignment,low=1824,top=18419,res=227):
    entry=d.index(ref[0xd248:0xd26a])
    log=next(cs.disasm(d[entry+48:entry+52],entry+48)).op_str
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    u.mem_map(0x10000,0x60000)
    u.mem_write(0x10000,d)
    u.mem_write(0x10000+int(log[1:],16),bytes.fromhex('7047'))
    for reg,val in [(UC_ARM_REG_R0,0x40000),(UC_ARM_REG_R2,top*M&0xffffffff),(UC_ARM_REG_R3,top*M>>32),(UC_ARM_REG_SP,0x50000),(UC_ARM_REG_LR,0x60001)]:
        u.reg_write(reg,val)
    u.mem_write(0x4000f,pack('<BI',high,alignment))
    u.mem_write(0x50000,pack('<IIQII',low*M,res*M,size*M,0x41000,0x41008))
    u.emu_start(0x10001+entry,0x60000,count=1500)
    assert u.reg_read(UC_ARM_REG_PC)==0x60000
    return tuple(x/M for x in unpack('<QQ',u.mem_read(0x41000,16)))
for f in sorted(root.glob('*-abl3.bin')):
    d=f.read_bytes()
    print(f.name,hex(d.find(ref[0xd248:0xd26a])))
    for align in (0xffffff,0xfff100,0xffff00,0):
        for high,size in [(0,512),(1,512),(1,256)]:
            print(hex(align),high,size,run(d,high,size,align))
import zlib
now=Path('recovery-dec06/NOW1.ROM').read_bytes()
for p in sorted(root.parent.glob('*/ABL3~*')):
    d=zlib.decompress(p.read_bytes()[256:])
    entry=d.find(ref[0xd248:0xd26a])
    print(p.parent.name,hex(entry))
    if entry<0:continue
    for high,size,i in [(0,512,0xd571),(1,512,0xd32c),(1,256,0xd3ad)]:
        start,length=unpack('<QQ',now[i+34:i+50])
        assert length==size*M
        assert run(d,high,size,0xffffff)==(start/M,start/M+size)
for a in [0xffe000,0xfff000,0xfff100,0xfff800,0xffffff]:
    print('default ceiling',hex(a),run(ref,0,512,a,2048),run(ref,1,512,a,2048),run(ref,1,256,a,2048))
def tokens(d,stop):
    i=stop
    while d[i-4]==1:i-=4
    value=stop+4
    out={}
    for j in range(i,stop,4):
        word=int.from_bytes(d[j:j+4],'little')
        width=1+((word>>21)&7)
        out[(word>>8)&8191]=(hex(value),int.from_bytes(d[value:value+width],'little'))
        value+=width
    return out
for file in ['board-stock.bin','read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM']:
    data=Path('recovery-dec06',file).read_bytes()
    for stop in (0xab1204,0xab12b0):
        fields=tokens(data,stop)
        print(file,[(hex(k),fields.get(k)) for k in (0x302,0x715,0x716)])
        assert fields[0x716][1]==0xfff100 and fields[0x715][1]==int(file in ("board-stock.bin","read1.bin"))
for p in sorted(root.parent.glob('*/ABL3~*')):
    d=zlib.decompress(p.read_bytes()[256:])
    for high,size,i in [(0,512,0xd571),(1,512,0xd32c),(1,256,0xd3ad)]:
        start,length=unpack('<QQ',now[i+34:i+50])
        assert run(d,high,size,fields[0x716][1],2048)==(start/M,start/M+size)
    print('board mask and default ceiling match',p.parent.name)
