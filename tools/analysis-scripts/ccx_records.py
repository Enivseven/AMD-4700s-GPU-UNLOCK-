from pathlib import Path
import struct
from collections import Counter
import hashlib
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdCcxVhAriDxe/*image section/body.bin')):
 d=p.read_bytes()
 def get(fmt,i):return struct.unpack_from('<'+fmt,d,i)
 hits=[i for i in range(len(d)-36) if d[i:i+4]==b'\1\0\0\0' and get('I',i+12)==(3,) and get('IQ',i+24)==(4,0)]
 for i in hits:
  if get('Q',i+4)[0]>=len(d):continue
  for stage in (i,i+12):
   t,l=get('IQ',stage)
   if not l or l>=len(d):continue
   print(p.parts[2],hex(stage),t,hex(l))
   for j in range(32):
    a=get('Q',l+8*j)[0]
    if not a:break
    k,r=get('IQ',a)
    q=r;counts=Counter()
    for _ in range(500):
     op=get('H',q)[0];q+=2
     if op==65535:break
     counts[op]+=1
     if op in (6,7,8,9,10):print('special',hex(q),op,d[q:q+24].hex())
     q+=[12,16,18,20,26,24,16,24,12,16,16][op]
    assert op==65535
    print('stream',k,hex(r),dict(counts),hashlib.sha256(d[r:q]).hexdigest())
