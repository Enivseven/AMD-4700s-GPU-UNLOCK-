"""Offline cross-check of reserved UMA, VFCT and the archived BAR0 experiment."""
from pathlib import Path
import json,struct,hashlib,re
out=Path(__file__).parent
logs=Path('logs/live-bios')
def u16(b,i):return struct.unpack_from('<H',b,i)[0]
raw=(out/'round60-compare.txt').read_text()
assert raw.startswith((out/'round60-read.txt').read_text())
assert raw.split()[1]==(out/'round59-tail.txt').read_text().split()[1]==(out/'round58-state.txt').read_text().split()[0]
v=(logs/'bc250-reference-vfct-dec08.bin').read_bytes()
assert hashlib.sha256(v).hexdigest() in (out/'round59-vfct.txt').read_text()
off=struct.unpack_from('<I',v,52)[0]
length=struct.unpack_from('<I',v,off+24)[0]
rom=v[off+28:off+28+length]
master=u16(rom,u16(rom,0x48)+32)
for slot,cpu in [(30,0x46ffff800),(15,0x46ffffc00)]:
    address=u16(rom,master+4+2*slot)
    data=rom[address:address+1024]
    sha=hashlib.sha256(data).hexdigest()
    assert len(data)==1024 and f'{cpu:#x} nonzero {1024-data.count(0)} sha256 {sha}' in raw
    if slot==30:
        assert data[:4]==bytes.fromhex('0004010b')
        assert sha==json.loads((logs/'c03-integrated-system-body-comparison.json').read_text())['sha256']
    else: assert data==bytes(1024)
    print('MATCH',slot,hex(address),hex(cpu),sha)
pairs=[json.loads(line) for line in (logs/'c03-direct-header-pair-once.jsonl').read_text().splitlines()]
assert [(r['gate'],r['atom'],r['discovery']) for r in pairs]==[(0,'ffffffff','ffffffff'),(1,'0004010b','3fffffff'),(0,'ffffffff','ffffffff')]
assert 'prefix 3fffffff all_ff False signature_position -1 IPDS_position -1' in raw
print('CPU discovery prefix matches previous BAR0 read-enabled sample')
ip=json.loads((out/'round49-ipd.json').read_text())
def walk(x):
    if isinstance(x,dict):
        if x.get('name')=='NBIF' and x.get('instance')==0:yield x
        for y in x.values():yield from walk(y)
    if isinstance(x,list):
        for y in x:yield from walk(y)
nbif,=walk(ip)
addr=int(nbif['bases'][2],16)+0xff
assert addr==0xe1f and addr*4==0x387c
rows=(out/'round55-atom.tsv').read_text().splitlines()
assert any(x.startswith('26\t0xa57e\tOR REG[0x0e1f].BYTE0, IMM[BYTE0]=0x3') for x in rows)
print('ATOM 26 FB enable byte offset',hex(addr*4))
