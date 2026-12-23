"""Robin5 CBS native table dispatch and full serializer, synthetic caller."""
from p5_setup_pcd import *
import struct
r=next(root.glob('Robin5*.dump'))
d=next(r.glob('**/*CbsBasePei/*image section/body.bin')).read_bytes()
b=0x9eba21c
assert d[0x13c30:0x13c48]==pack('<6I',0xffffffff,0,0,0,b+0x3530,0xfffffffe)
def run(key,size,mode,chip):
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(b&~4095,0x20000)
 u.mem_write(b,d)
 u.mem_map(0x10000,0x60000)
 fp=0x30000
 u.reg_write(UC_X86_REG_EBP,fp)
 u.reg_write(UC_X86_REG_ESP,fp-0x1000)
 u.mem_write(fp-8,pack('<II',chip,0))
 u.mem_write(fp+12,pack('<II',0x40000,key))
 u.mem_write(0x40004,pack('<I',0x41000))
 u.mem_write(0x41000,pack('<III',0x50000,0x41008,size))
 data=bytearray(fallback)
 data[0x6a4]=mode
 u.mem_write(fp-0x8c8,bytes(data))
 calls=[]
 def hook(u,a,n,_):calls.append(u.reg_read(UC_X86_REG_EAX))
 u.hook_add(UC_HOOK_CODE,hook,begin=b+0x305,end=b+0x305)
 u.emu_start(b+0x20a,b+0x332,count=40000)
 assert u.reg_read(UC_X86_REG_EIP)==b+0x332
 length=int.from_bytes(u.mem_read(0x41008,4),'little')
 out=bytes(u.mem_read(0x50000,0x5000))
 print(hex(key),hex(chip),size,mode,list(map(hex,calls)),length,out[:12].hex())
 return calls,length,out
for chip in (0x840f00,0):
 assert run(0xb0000001,0,15,chip)[2][:4]==bytes(4)
 calls,n,empty=run(0xfffffffe,0,15,chip)
 assert calls==[b+0x3530] and 32<n<0x5000 and not any(empty)
 images=[run(0xfffffffe,n,m,chip)[2] for m in (0,1,15)]
 assert images[0][:4]==b'$INV'
 changes=[i for i in range(len(empty)) if len({x[i] for x in images})>1]
 print('changed offsets',changes)
 assert len(changes)==1
 pos=changes[0]
 assert images[0][pos-3:pos]==bytes.fromhex('321300')
