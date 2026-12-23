"""Offline comparison of the exact archived C03 and P3 releases."""
from pathlib import Path
import zlib, hashlib, struct
root=Path('extracted')
def single(seq):
    p,=seq
    return p
def images(pattern):
    d=single((root/'psp').glob(pattern))
    for p in sorted(d.iterdir()):
        if not p.name.startswith(('ABL','SMU_OFF','UMC_FW')): continue
        data=p.read_bytes()
        tag=p.name.split('~')[0]
        if tag.startswith('ABL'):
            body=zlib.decompress(data[256:])
            if tag=='ABL1':
                archived='bc250-p3' if pattern.startswith('bc') else '4700s-c03'
                assert body==(root/'psp/abl-full'/(archived+'.bin')).read_bytes()
        else:
            assert len(data)==(262144 if tag.startswith('SMU') else 65536)+512
            body=data[256:-256]
        yield tag,(p.name,body)
    tree=single((root/'uefi').glob(pattern+'*.dump' if not pattern.endswith('*') else pattern+'.dump'))
    gop=single(single(tree.rglob('*DFD5316F*')).rglob('body.bin')).read_bytes()
    assert gop[:2]==b'MZ'
    yield 'GOP',('DFD5316F',gop)
a=dict(images('4700s-c03--C03.fd'))
b=dict(images('bc250-3-00-bin*'))
assert a.keys()==b.keys() and len(a)==9
values=(0x50114,0x30300130,0x3030014c,0x3030015c,0x30300160,0x30300164,0x8db00301,0x40023)
print('component','same_body','board','file','length','sha256','literal_hits',sep='\t')
for k in a:
    same=a[k][1]==b[k][1]
    for label,group in [('C03',a),('P3',b)]:
        name,body=group[k]
        hits=[]
        for v in values:
            pos=0
            while (i:=body.find(struct.pack('<I',v),pos))!=-1:
                hits.append(f'{v:#x}@{i:#x}')
                pos=i+1
        print(k,int(same),label,name,len(body),hashlib.sha256(body).hexdigest(),','.join(hits) or '-',sep='\t')
