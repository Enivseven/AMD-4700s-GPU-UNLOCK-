"""Find candidate direct operations only. No control flow inferred."""
from pathlib import Path
rom=next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()
live=Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:]
w=lambda p:int.from_bytes(rom[p:p+2],'little')
table=w(w(w(72)+30)+4+2*0x16)
end=table+w(table)
assert table==0xa676 and end==0xaccd and rom[table:end]==live[table:end]
print('hw name pc operation attr immediate_or_source')
for row in Path('logs/xtensa/p5-snapshot-names.txt').read_text().splitlines()[1:]:
    a,n,_=row.split()
    ix=(int(a,16)-0x1100000)//4
    for p in range(table+6,end-4):
        if w(p+2)!=ix or rom[p] not in (1,13,92):continue
        attr=rom[p+1]
        op={1:'move',13:'or',92:'mask'}[rom[p]]
        if op=='move' and attr in (0,1,2,5):
            size={0:2,1:1,2:1,5:4}[attr]
            src=hex(int.from_bytes(rom[p+4:p+4+size],'little'))
        else:src='-'
        print(a,n,hex(p),op,hex(attr),src)
for start,indices in [(0xa7de,[0x2973,0x2afa,0x2702,0x277b,0x2a0a]),(0xaab5,[0xcc00,0xcc1e,0xcc44,0xcc34,0xcc3c,0xcc4a])]:
    for j,index in enumerate(indices):
        pc=start+j*8
        assert rom[pc:pc+2]==b'\x01\x05' and w(pc+2)==index
