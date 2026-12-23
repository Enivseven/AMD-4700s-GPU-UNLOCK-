"""Cross-check stock variable GUIDs against both consumers and saved NVAR slots."""
from pathlib import Path
from uuid import UUID
root=Path('recovery-dec06')
te,=(root/'board-stock.bin.dump').glob('**/11 MemDetect/1 TE image section/body.bin')
pe,=(root/'board-stock.bin.dump').glob('**/15 NbDxe/1 PE32 image section/body.bin')
for key,slot,t,p in [('AmiMemInfo',13,0x9e139e0,0x1b60),('NBMemoryLength',12,0x9e13a10,0x1b70)]:
    off=t-0x9e130b0
    guid=te.read_bytes()[off:off+16]
    assert guid==pe.read_bytes()[p:p+16]
    for f in ('read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM'):
        d=(root/f).read_bytes()[:131072]
        assert d[-(slot+1)*16:-slot*16]==guid
    print(key,UUID(bytes_le=guid),hex(t),hex(p),slot)
