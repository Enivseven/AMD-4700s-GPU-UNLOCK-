"""Offline primary PSP inventory and check for additional raw directory markers."""
from pathlib import Path
import struct,re,csv,sys
root=Path('extracted/uefi')
rows=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
rows.writerow(['image','primary_count','extra_directory_candidates','aligned_PS1','nested_in_28_PS1','type02','type0c','type20','type28','type45'])
for image in [*sorted(root.glob('4700s-c*--C*.fd')),root/'live-4700s-stock/stock.fd',*sorted(root.glob('bc250-[235]-00-bin*.fd'))]:
    b=image.read_bytes()
    assert len(b)==1<<24
    candidates=[]
    for match in re.finditer(rb'\$(PSP|PL2)',b):
        off=match.start()
        if off+16>len(b): continue
        n=struct.unpack_from('<I',b,off+8)[0]
        if 0<n<=1024 and off+16+n*16<=len(b): candidates.append(off)
    base=0x8e0000
    assert base in candidates
    candidates.remove(base)
    n=struct.unpack_from('<I',b,base+8)[0]
    entries={}
    driver_ranges=[]
    for i in range(n):
        k,sz,addr=struct.unpack_from('<IIQ',b,base+16+i*16)
        if k&255==40: driver_ranges.append(range(addr&0xffffff,(addr&0xffffff)+sz))
        entries.setdefault(k&255,[]).append(addr&0xffffff)
    markers={m.start()-16 for m in re.finditer(rb'\$PS1',b) if m.start()%256==16}
    other=markers.difference(*entries.values())
    assert all(any(x in span for span in driver_ranges) for x in other)
    def fmt(xs):return ','.join(map(hex,sorted(xs))) or '-'
    rows.writerow([image.name,n,fmt(candidates),len(markers),fmt(other),*[fmt(entries.get(k,[])) for k in (2,12,32,40,69)]])
