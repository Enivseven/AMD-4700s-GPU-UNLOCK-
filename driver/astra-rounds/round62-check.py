"""Reproduce the two address domains and compare them to saved captures."""
from pathlib import Path
import struct,csv,sys
b=Path(__file__).resolve().parent
r=Path.home()/'ai-projects/amd-4700s-research'
rom,=(r/'extracted/atom').glob('bc250-3-00-bin*.rom')
rom=rom.read_bytes()
vf=(r/'logs/live-bios/bc250-reference-vfct-dec08.bin').read_bytes()
live=vf[struct.unpack_from('<I',vf,52)[0]+28:]
assert rom[0xa676:0xa806]==live[0xa676:0xa806]
assert rom[0xa67b]==0 and rom[0xa686:0xa688]==b'\x52\x06'
ins={int(pc,16):op for slot,pc,op in list(csv.reader((b/'round55-atom.tsv').open(),delimiter='\t'))[1:] if slot=='22'}
assert [i for i in sorted(ins) if i<0xa806 and ins[i].startswith(('JUMP','CALL','SWITCH','EOT'))]==[0xa686]
assert rom[0xa6d5:0xa6ea]==bytes.fromhex('14 05 00 06 0e 0d 00 3f 00 2c 05 00 01 00 00 00 01 01 86 29 00')
assert ins[0xa7ac].startswith('MOV REG[0x2975]') and ins[0xa7cc].startswith('MOV REG[0x2976]')
def geometry(base,offset,mib):
    if not (0<mib<=65536 and mib%16==0 and base<0x100000 and offset<0x100000):
        raise ValueError('invalid geometry')
    count=mib//16
    top=base+count-1
    return {0x2980:base,0x2981:top,0x296b:offset,0x2975:offset,0x2976:offset+count-1,
            0x2985:base<<6,0x2986:(top<<6)|63}
def inputs(board):
    line=(b/f'round61-{board}.txt').read_text().splitlines()[1]
    return int(line.split()[2].split('=')[1],16)
old={}
for line in (b/'register-diff.txt').read_text().splitlines():
    f=line.split()
    if len(f)==4 and f[0].startswith('0x') and f[1].startswith('mm'):
        old[int(f[0],16)+0x1260]=tuple(int(x,16) for x in f[2:])
bc=geometry(0xf400,0x450,inputs('bc250'))
local=geometry(0x460,0x460,inputs('local'))
assert all(old[k][1]==v for k,v in bc.items())
assert bc[0x2986]+1==0x3d0800 and local[0x2986]+1==0x11c00
assert (local[0x2986]+1)<<18==0x470000000
print('dword  BC-observed/model   4700S-old  4700S-model (inclusive)')
for k in sorted(bc):
    print(f'{k:#06x} {bc[k]:#010x}          {old[k][0]:#010x} {local[k]:#010x}')
def classify(s):
    if any(s[k]==0xffffffff for k in [*local,0x2002,0x277b,0x2702,0x2afa]):
        return 'unavailable or incomplete GC read'
    state=tuple((s[0x2002]>>i)&1 for i in (16,20))
    return f'EA_busy,link_busy={state} atom277b={s[0x277b]:#x} geometry_deltas={[hex(k) for k,v in local.items() if s[k]!=v]}'
ok={**local,0x2002:0x8008,0x277b:1,0x2702:0xde8bff0,0x2afa:0x3f3f3f4f}
assert 'geometry_deltas=[]' in classify(ok)
assert 'unavailable' in classify({**ok,0x2980:0xffffffff})
assert '(1, 1)' in classify({**ok,0x2002:0x118008})
assert '0x2975' in classify({**ok,0x2975:0})
for file in sys.argv[1:]:
    lines=Path(file).read_text().splitlines()
    assert len(lines)==4 and lines[0].endswith('0x13fd')
    for line in lines[1:]:
        print(classify({int(k,16):int(v,16) for k,v in (p.split('=') for p in line.split()[2:])}))
