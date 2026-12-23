"""Recover the actual policy operand at each graphics consumer independently."""
from pathlib import Path
import re,struct
def read(d,i):return struct.unpack_from('<I',d,i)[0]
for root in sorted(Path('extracted/uefi').glob('*.dump')):
    db=next(root.glob('**/*PcdPeim/0 Raw section/body.bin')).read_bytes()
    assert len(db)==read(db,20), (len(db),read(db,20))
    result=[]
    for mod,sig in [('GfxARIPei','ff50045984c0751133c08947f8'),('BaseARIPei','ff50045933c984c00f94c1'),('PcieARIPei','ff500483c41484c0742e6a046afb689c341210'),('SmuV10Dxe','ff5008413a..8b442430750ba840740783e0bf')]:
        code=next(root.glob('**/*AmdNbio'+mod+'/*image section/body.bin'),None)
        if not code:result.append('absent');continue
        d=code.read_bytes()
        matches=list(re.finditer(sig,d.hex()))
        if len(matches)!=1:result.append('unmatched');continue
        i=matches[0].start()//2
        if d[i-2]==106:t=d[i-1]
        elif d[i-5] in (185,104):t=read(d,i-4)
        else:result.append('operand?');continue
        assert t<=struct.unpack_from('<H',db,64)[0]
        x=read(db,read(db,36)+4*(t-1))
        p=x&0xfffff
        assert x>>24==1 and p<read(db,20)+read(db,32)
        result.append(f'{t:x}@{p:x}={db[p] if p<len(db) else 0}')
    print(root.name,*result)
