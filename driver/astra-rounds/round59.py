"""Reproduce the BC P3 firmware handoff comparison from the research root."""
from pathlib import Path
import struct,hashlib,subprocess,re
out=Path(__file__).parent
def read(n):return (out/('round59-'+n+'.txt')).read_text()
def single(paths):
    p,=paths
    return p
def u16(b,i):return struct.unpack_from('<H',b,i)[0]
def u32(b,i):return struct.unpack_from('<I',b,i)[0]
vf=Path('logs/live-bios/bc250-reference-vfct-dec08.bin').read_bytes()
assert hashlib.sha256(vf).hexdigest() in read('vfct') and read('vfct').split()[0] in read('identity')
assert vf[:4]==b'VFCT' and len(vf)==u32(vf,4) and sum(vf)%256==0 and vf[32:36]==b'GOP1'
p=u32(vf,52)
bus,dev,fn,vendor,did,sv,sd,rev,size=struct.unpack_from('<IIIHHHHII',vf,p)
assert (bus,dev,fn,vendor,did)==(1,0,0,0x1002,0x13fe)
live=vf[p+28:p+28+size]
rom=single(Path('extracted/atom').glob('bc250-3-00-bin*.rom')).read_bytes()
assert len(rom)==len(live)==size==55296 and sum(rom)%256==sum(live)%256==0
assert not any(vf[p+28+size:])
master=u16(rom,u16(rom,0x48)+32)
table=lambda i:u16(rom,master+4+2*i)
assert rom[master:master+u16(rom,master)]==live[master:master+u16(rom,master)]
fw,usage,sys=map(table,[4,11,30])
assert rom[fw+2:fw+4]==bytes([3,1]) and rom[sys+2:sys+4]==bytes([1,11])
assert u32(rom,fw+16)==0 and u32(live,fw+16)==1
assert rom[usage+4:usage+12]==bytes(8) and live[usage+4:usage+12]==bytes(8)
print('VFCT payload',size,'bytes, extra zero padding',len(vf)-p-28-size)
for i in [4,6,11,15,30]:
    t=table(i)
    print('data slot',i,hex(t),'size',u16(rom,t),'rev',rom[t+2],rom[t+3])
diff=[i for i in range(size) if live[i]!=rom[i]]
assert len(diff)==24
with (out/'round59-changes.tsv').open('w') as f:
    print('ROM_offset','data_slot','relative','archived','VFCT',sep='\t',file=f)
    for i in diff:
        t=next((k for k in (4,6,15,30) if table(k)<=i<table(k)+u16(rom,table(k))),None)
        assert t or i==0x21
        print(hex(i),t or 'ROM',hex(i-table(t)) if t else '-',hex(rom[i]),hex(live[i]),sep='\t',file=f)
print('firmware_capability',u32(rom,fw+16),u32(live,fw+16))
print('memory type / channels',rom[sys+42:sys+44].hex(),live[sys+42:sys+44].hex())
for mib in [512,256]:
    start_kib=(mib<<10)-32
    offset=(start_kib<<10)+((32*1024-2048)&65535)
    assert offset==(mib<<20)-2048
    print(mib,'MiB conditional offsets',hex(offset),hex(offset+1024))
gop=single(next(Path('extracted/uefi').glob('bc250-3-00-bin*.dump')).glob('**/*DFD5316F*/body.bin'))
g=gop.read_bytes()
assert g[0x490:0x4a0]==vf[36:52]
assert g[0x66b1:0x66b5]==b'VFCT' and g[0x670d:0x6711]==b'GOP1'
assembly=subprocess.check_output(['objdump','-d','-Mintel','--no-show-raw-insn',str(gop)],stderr=subprocess.DEVNULL,text=True)
ranges=[(0x4d30,0x4f44),(0x66af,0x6730),(0x6ab8,0x6b88),(0x7a3c,0x7ae6),(0x7f34,0x8056),(0x9f14,0x9f69),(0xb508,0xb5c4)]
with (out/'round59-gop.asm').open('w') as f:
    for s in assembly.splitlines():
        m=re.match(r'\s*([0-9a-f]+):',s)
        if m and any(lo<=int(m[1],16)<hi for lo,hi in ranges):print(s,file=f)
for address,op in [(0x4df0,'call   0x7aa4'),(0x4f21,'or     DWORD PTR [rax+0x10],0x1'),(0x7adc,'call   0xb508')]:
    assert f'{address:x}:\t{op}' in assembly
boot,flags=read('boot'),read('flags')
for data,markers in [(boot,['Fetched VBIOS from VFCT','SMU is initialized successfully','active_cu_number 24']),(flags,['ACPI: VFCT','0006 -> 0007','0x00580600'])]:
    blocks=re.split(r'^BOOT -?\d+$',data,flags=re.M)[1:]
    assert len(blocks)==8
    for block in blocks:
        assert all(m in block for m in markers) and 'GPU posting' not in block
assert 0xdc3190+0x2bfab0==0x1082c40
print('8/8 BC boots with VFCT, command 0006 to 0007, SMU 0x00580600 and 24 CUs')
