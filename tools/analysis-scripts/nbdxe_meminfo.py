"""Replay stock NbDxe's two descriptor loops, stopping before variable services."""
from pathlib import Path
from itertools import permutations
from struct import pack,unpack
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64
from unicorn.x86_const import UC_X86_REG_RSP,UC_X86_REG_RDI,UC_X86_REG_RIP
root=Path('recovery-dec06')
image,=(root/'board-stock.bin.dump').glob('**/15 NbDxe/1 PE32 image section/body.bin')
code=image.read_bytes()
def replay(order,prior):
    cpu=Uc(UC_ARCH_X86,UC_MODE_64)
    cpu.mem_map(0x100000,0x10000)
    cpu.mem_write(0x100000,code)
    cpu.reg_write(UC_X86_REG_RSP,0x108000)
    cpu.reg_write(UC_X86_REG_RDI,0x109000)
    cpu.mem_write(0x10902a,pack('<I',len(order))+b''.join(pack('<QQII',*row,0) for row in order))
    if prior:cpu.mem_write(0x108040,prior)
    cpu.emu_start(0x100000+(0x896 if prior else 0x98a),0x10095b,count=500)
    assert cpu.reg_read(UC_X86_REG_RIP)==0x10095b
    return bytes(cpu.mem_read(0x108040,40))
d=(root/'NOW1.ROM').read_bytes()
prior=d[0xd3ad+10:0xd3ad+50]
target=d[0xd571+10:0xd571+50]
M=1<<20
rows=[(0,1296*M,1),(1296*M,512*M,2),(1808*M,16*M,4),(1824*M,224*M,1),(4096*M,14323*M,1)]
for seed in (None,prior):
    matches=0
    for order in permutations(rows):
        out=replay(order,seed)
        assert (out==target)==(order.index(rows[0])<order.index(rows[3]))
        matches+=out==target
    print('existing',bool(seed),'matching orders',matches,'of 120')
    for test in (rows,rows[::-1]):
        print([hex(x) for x in unpack('<IIQQQQ',replay(test,seed))])
