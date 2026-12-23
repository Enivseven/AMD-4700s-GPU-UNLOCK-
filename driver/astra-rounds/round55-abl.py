"""Run from the research root with Capstone. Addresses are decompressed file offsets."""
from pathlib import Path
import struct
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
root=Path('extracted/psp')
print('image','condition','literal','load','wrapper','backing_store','descriptor_store',sep='\t')
for p in sorted((root/'abl-full').glob('*.bin'))+[root/'abl-all-full/live-4700s-stock.bin']:
    b=p.read_bytes()
    def unique(s):
        sig=bytes.fromhex(s)
        assert b.count(sig)==1,p
        return b.index(sig)
    def literal(pos,reg,value):
        inst=struct.unpack_from('<H',b,pos)[0]
        assert inst>>8==0x48+reg
        off=((pos+4)&~3)+4*(inst&255)
        assert struct.unpack_from('<I',b,off)[0]==value
        return off
    a=unique('40f227612046')-2
    lit=literal(a,2,0x8db00301)
    ins=list(md.disasm(b[a-32:a+24],a-32))
    assert [i.mnemonic for i in ins[:4]]==['ldr','ldr','cmp','beq']
    assert [i.op_str for i in ins[:3]]==['r0, [r4, #0xc]','r0, [r0, #0x28]','r0, #0']
    for n,val in enumerate([0x20d1000,0x1081018,0x8db00301,0x7d0072]):
        literal(a-24+n*12,2,val)
        assert ins[5+n*4].op_str==f'r1, #{0x625+n:#x}'
        assert ins[7+n*4].mnemonic=='bl' and ins[7+n*4].op_str==ins[7].op_str
    wrapper=int(ins[7].op_str[1:],0)
    k=unique('41f69c02')
    assert k-10==unique('41f60c22')
    literal(k-6,0,0x08000114)
    literal(k+26,0,0x6837c0)
    assert b[k-4:k-2]==b[k+28:k+30]==bytes.fromhex('8850')
    print(p.stem,*map(hex,[a-26,lit,a,wrapper,k-4,k+28]),sep='\t')
