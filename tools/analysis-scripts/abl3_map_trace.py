from pathlib import Path
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
d=Path('extracted/psp/abl-all-full/4700s-c0a-abl3.bin').read_bytes()
cs=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
cs.skipdata=True
for a,b in [(0x50f8,0x52b4),(0x5300,0x5e80),(0x60f8,0x6d00),(0x6e00,0x7328),(0x74e4,0x780c),(0x7f5c,0x7fbc),(0xd248,0xd6d0),(0xd700,0xd940)]:
 for x in cs.disasm(d[a:b],a):print(f'{x.address:04x}',x.mnemonic,x.op_str)
