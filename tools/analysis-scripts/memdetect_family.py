"""Normalize TE HIGHLOW relocation sites before comparing memory selectors."""
import hashlib,struct
from pathlib import Path
from collections import defaultdict
groups=defaultdict(list)
stock=next(Path('recovery-dec06').glob('**/11 MemDetect/*image section/body.bin'))
needle=stock.read_bytes()[0x317:0x394]
paths=[stock,*sorted(Path('extracted/uefi').glob('*.dump/**/*MemDetect/*image section/body.bin'))]
for p in paths:
    d=bytearray(p.read_bytes())
    raw=hashlib.sha256(d).hexdigest()
    assert d[:4]==b'VZL\x01' and d.count(needle)==1
    pos=d.index(needle)
    delta=struct.unpack_from('<H',d,6)[0]-40
    base,rva,n=struct.unpack_from('<QII',d,16)
    d[16:24]=bytes(8)
    i=rva-delta
    end=i+n
    while i<end:
        page,size=struct.unpack_from('<II',d,i)
        assert 8<=size<=end-i
        for j in range(i+8,i+size,2):
            x=struct.unpack_from('<H',d,j)[0]
            if not x:continue
            assert x>>12==3
            k=page+(x&4095)-delta
            v=struct.unpack_from('<I',d,k)[0]
            assert base<=v<base+len(d)+delta
            struct.pack_into('<I',d,k,v-base)
        i+=size
    key=hashlib.sha256(d).hexdigest()
    groups[key].append((p,bytes(d)))
    print(raw,key,hex(pos),p.parts[2])
for key,group in groups.items():
    print(len(group),key,group[0][0].parts[2])
    ref=next(iter(groups.values()))[0][1]
    if len(ref)==len(group[0][1]):
        print('differences',[(hex(i),a,b) for i,(a,b) in enumerate(zip(ref,group[0][1])) if a!=b][:12])
