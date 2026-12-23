"""Offline cross-check of the archived ATOM, PMFW and sampled MMIO evidence."""
from pathlib import Path
import struct, csv
b=Path(__file__).resolve().parent
r=Path.home()/'ai-projects/amd-4700s-research'
def one(pattern):
    p,=r.glob(pattern)
    return p.read_bytes()
def u32(data,pos):
    return struct.unpack_from('<I',data,pos)[0]
roms=[one(f'extracted/atom/bc250-{v}-00-bin*.rom') for v in (2,3,5)]
assert len(set(roms))==1
vf=one('logs/live-bios/bc250-reference-vfct-dec08.bin')
live=vf[u32(vf,52)+28:]
targets={0x2afa:0x3f3f3f4f,0x2702:0xde8bff0,0x277b:1,0x2a0a:0x20081607}
for n,(addr,value) in enumerate(targets.items()):
    pos=0xa7e6+8*n
    for data in [*roms,live]:
        assert struct.unpack_from('<HHI',data,pos)==(0x501,addr,value)
    print(f'ATOM +{pos:#x} dword {addr:#x} GC {addr-0x1260:#x} value {value:#010x}')
p3,p5=[one(f'extracted/psp/bc250-{v}-00-bin*/SMU_OFFCHIP_FW*')[256:-256] for v in (3,5)]
assert p5==one('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin')
def literal(data,pc,reg):
    assert data[pc]==(reg<<4)|1
    return u32(data,((pc+3)&~3)+(int.from_bytes(data[pc+1:pc+3],'little')-65536)*4)
for pc,reg,value in [(0x200fb,3,0x1109a00),(0x200fe,2,0xfffe7fff),(0x20115,9,0x8000),(0x20130,9,0x1107e00),(0x20133,11,0x100000),(0x20146,12,0x10000),(0x2a349,7,0x1109a00),(0x2a694,6,0x1109a00)]:
    alt=pc-(0x1e0 if pc<0x21000 else 0x340)
    x,y=literal(p3,alt,reg),literal(p5,pc,reg)
    print(f'P3 {alt:#x} P5 {pc:#x} a{reg} {x:#x} {y:#x}')
    assert x==y==value
for lo,hi in [(0x20118,0x2012d),(0x20136,0x20146),(0x20149,0x20178),(0x2a497,0x2a4a0),(0x2a743,0x2a74c)]:
    delta=0x1e0 if lo<0x21000 else 0x340
    assert p3[lo-delta:hi-delta]==p5[lo:hi],hex(lo)
for smn,dword in [(0x1109a00+0x3ec,0x277b),(0x1107e00+0x208,0x2002),(0x1109a00+0x208,0x2702)]:
    assert smn==0x1100000+4*dword
rows=list(csv.DictReader((b/'round43-comparison.csv').open()))
named=[row for row in rows if row['dword']=='0x151a']
assert len(named)==16 and all(row['4700s']==row['bc250']=='0x0' for row in named)
assert not any(row['dword']=='0x151b' for row in rows)
for board in ('bc250','local'):
    lines=(b/f'round61-{board}.txt').read_text().splitlines()[1:]
    assert len(lines)==3
    for line in lines:
        sample={int(k,16):int(v,16) for k,v in (s.split('=') for s in line.split()[2:])}
        for a,v in {**targets,0x277a:0}.items():
            assert sample[a]==(v if board=='bc250' else 0xffffffff)
    print(board, '3 verified samples', 'GC unavailable' if board=='local' else 'reference matches')
