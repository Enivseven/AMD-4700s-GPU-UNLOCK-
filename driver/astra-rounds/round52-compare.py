"""Read-only comparison of archived SPI components against the public C03 file."""
import hashlib,struct,csv,sys
from pathlib import Path
out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
out.writerow(('archive','sha256','primary_types','same_directory_as_C03','identical_payloads','different_or_extra_types'))
def parse(p):
 b=p.read_bytes()
 assert len(b)==1<<24 and b[0x8e0000:0x8e0004]==b'$PSP'
 base=0x8e0000
 n=struct.unpack_from('<I',b,base+8)[0]
 assert 0<n<128
 parts={}
 for i in range(n):
  t,size,addr=struct.unpack_from('<IIQ',b,base+16+i*16)
  t&=255
  start=addr&0xffffff
  assert t not in parts and size and start+size<=len(b)
  parts[t]=b[start:start+size]
 return hashlib.sha256(b).hexdigest(),b[base:base+16+16*n],parts
c03=Path('extracted/uefi/4700s-c03--C03.fd')
_,directory,ref=parse(c03)
files=[c03,*sorted(Path('live-bios').glob('c03-approved-*/c03-independent.bin')),*sorted(Path('live-bios').glob('gfxmode-*/after.bin'))]
assert len(files)>=3
for p in files:
 digest,d,parts=parse(p)
 diff=sorted(t for t in ref.keys()|parts.keys() if ref.get(t)!=parts.get(t))
 out.writerow((p,digest,','.join(map(hex,parts)),directory==d,len(ref.keys()|parts.keys())-len(diff),','.join(map(hex,diff)) or '-'))
