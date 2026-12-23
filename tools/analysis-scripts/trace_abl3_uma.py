"""Decode selected ABL3 Thumb blocks. Addresses are expanded body offsets."""
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from hashlib import sha256
root = Path(__file__).resolve().parents[1]
decoder = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
for name, ranges in {
    '4700s-c0a': [(0x5b2c,0x5b3c),(0x5c04,0x5c42),(0xd524,0xd5ac)],
    'bc250-p5': [(0x614c,0x61b2),(0x630e,0x6350),(0xd658,0xd67c),(0xe27c,0xe304)]
}.items():
    data = (root / f'extracted/psp/abl-all-full/{name}-abl3.bin').read_bytes()
    print(name,sha256(data).hexdigest())
    for start,end in ranges:
        for x in decoder.disasm(data[start:end],start):
            label = ''
            if x.mnemonic == 'adr':
                offset = ((x.address+4)&~3)+int(x.op_str.split('#')[1],0)
                label = repr(data[offset:offset+100].split(b'\0')[0])
            print(f'{x.address:06x} {x.mnemonic} {x.op_str}',label)
