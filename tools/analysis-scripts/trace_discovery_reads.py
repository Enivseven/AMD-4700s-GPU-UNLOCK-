"""Reconstruct the archived C03 indirect discovery read stream, offline."""
from pathlib import Path
import re, hashlib, collections
root=Path(__file__).resolve().parents[1]/'logs/ssd-evidence'
for kind in ('selectors','rreg'):
    p=root/f'c03-stock-discovery-{kind}.trace'
    events=[(op,int(reg,16),int(val,16)) for op,reg,val in re.findall(r'amdgpu_device_([rw])reg: 0x13fd, (0x\w+), (0x\w+)',p.read_text())]
    print(kind,len(events),events[:2])
    addresses=[]
    data=bytearray()
    low=high=None
    for op,reg,val in events[2:]:
        if (op,reg)==('w',0): low=val
        elif (op,reg)==('w',6): high=val
        elif (op,reg)==('r',1):
            if low is not None and high is not None:
                addresses.append(high<<32 | (low & 0x7fffffff))
            data.extend(val.to_bytes(4,'little'))
            low=None
        else: print('other',op,reg,val)
    if addresses:
        start=(events[1][2]<<20)-65536
        print(hex(addresses[0]),hex(addresses[-1]),len(addresses),'sequential',addresses==list(range(start,start+10240,4)))
    print(len(data),collections.Counter(data).most_common(4),hashlib.sha256(data).hexdigest())
for p in root.glob('bc250*ipd.bin'):
    b=p.read_bytes()
    print(p.name,len(b),b[:4].hex(),hashlib.sha256(b).hexdigest())
