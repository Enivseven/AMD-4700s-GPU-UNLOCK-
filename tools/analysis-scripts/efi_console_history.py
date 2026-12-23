from pathlib import Path
import struct,uuid,re
ifr=next(Path('disassembly').glob('board-stock-setup.bin.*txt')).read_text()
assert 'EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9, VarStoreId: 0x1, Size: 0x195' in ifr
for f in ['read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM']:
    d=(Path('recovery-dec06')/f).read_bytes()[:131072]
    assert uuid.UUID(bytes_le=d[0x1ff50:0x1ff60])==uuid.UUID('EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9')
    console=d[0x8386:0x83c4]
    assert console[6:18]==b'\xff\xff\xff\x83\x06ConOut\0'
    i=0x7f29
    assert d[i+10:i+17]==b'\x0aSetup\0'
    while True:
        n=int.from_bytes(d[i+6:i+9],'little')
        if n==0xffffff:break
        assert n>0
        i+=n
        assert d[i:i+6]==b'NVAR\x9f\x01'
    setup=d[i+10:i+415]
    if f=='read1.bin':base,con=setup,console
    assert con==console
    diff=[j for j in range(405) if setup[j]!=base[j]]
    print(f,hex(i),struct.unpack_from('<6H',setup,0x16d),diff)
    for j in diff:
        for l in ifr.splitlines():
            if f'VarStoreId: 0x1, VarOffset: {j:#X},'.lower() in l.lower():print(l.strip())
