"""Offline cross-check. Run from amd-4700s-research with Python 3."""
import csv, hashlib, struct
from pathlib import Path
out = Path(__file__).parent
rows = []
for ver in (2,3,5):
    image, = Path('extracted/uefi').glob(f'bc250-{ver}-00-bin-*.fd')
    raw = image.read_bytes()
    base = 0x8e0000
    assert raw[base:base+4] == b'$PSP'
    parts = {}
    for i in range(struct.unpack_from('<I',raw,base+8)[0]):
        kind,size,addr = struct.unpack_from('<IIQ',raw,base+16+16*i)
        start = addr & 0xffffff
        if kind & 255 in (2,8,0x20,0x28):
            assert start+size <= len(raw) and kind & 255 not in parts
            parts[kind & 255] = start, raw[start:start+size]
    root = Path('extracted/psp')/image.stem
    for kind,name in [(2,'PSP_FW_TRUSTED_OS'),(8,'SMU_OFFCHIP_FW'),(32,'HARDWARE_IP_CONFIG'),(40,'DRIVER_ENTRIES')]:
        p, = root.glob(name+'~*')
        assert p.read_bytes() == parts[kind][1]
        if kind == 8: version = p.name.split('_')[-1]
    wrapper = parts[8][1]
    body = wrapper[256:-256]
    assert len(body) == 0x40000
    def u(x): return struct.unpack_from('<I',body,x)[0]
    def entry(x): return 0 < x < len(body)-3 and body[x]==0x36 and body[x+2]==0
    def valid(t):
        ptr = struct.unpack_from('<8I',body,t)
        return (0x6000<=ptr[0] and ptr[-1]<0x9000 and sorted(ptr)==list(ptr)
                and all(entry(u(ptr[0]+i)) for i in (8,16)))
    table, = [t for t in range(0,len(body)-31,4) if valid(t)]
    def handler(q,msg):
        off = u(table+4*q)+8*msg
        assert off < u(table+4*(q+1)) and entry(u(off))
        return f'{off:#x}->{u(off):#x}'
    rows.append([image.name,version,hashlib.sha256(wrapper).hexdigest(),
                 *[hex(parts[k][0]) for k in (2,8,32,40)],hex(table),
                 *[handler(0,m) for m in (14,24,30)],handler(2,5)])
assert rows[0][2] == rows[1][2] != rows[2][2]
with (out/'round47-reference.tsv').open('w') as f:
    w = csv.writer(f,delimiter='\t')
    w.writerow('image version type8_sha256 tos_spi smu_spi ipd_spi drivers_spi table Q0_0e Q0_18 Q0_1e Q2_05'.split())
    w.writerows(rows)
