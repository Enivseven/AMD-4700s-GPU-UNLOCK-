"""Static AML template inventory. No AML execution."""
from pathlib import Path
import re,uuid,hashlib
def eisa(s):
 return (((ord(s[0])-64)<<10)|((ord(s[1])-64)<<5)|(ord(s[2])-64)).to_bytes(2,'big')+bytes.fromhex(s[3:])
assert eisa('PNP0A08')==bytes.fromhex('41d00a08')
guid=uuid.UUID('8267f5d5-a556-44f2-b8b4-45562e8c5bec')
codes=[f'AMD{x}' for x in range(3000,3024)]
markers={'packed':re.compile(b'\x0c'+eisa('AMD3000')[:3]+b'[\x00-\x09\x10-\x19\x20-\x23]'),
 'ascii':re.compile(b'AMD30(?:[01][0-9]|2[0-3])'),'wide':re.compile(b'A\0M\0D\x003\x000\x00(?:[01]\x00[0-9]|2\x00[0-3])'),
 'guid':re.compile(re.escape(guid.bytes_le)+b'|'+re.escape(guid.bytes))}
assert all(markers['packed'].fullmatch(b'\x0c'+eisa(c)) and markers['wide'].search(c.encode('utf-16le')) for c in codes)
positive=b'_HID\x0c'+eisa('PNP0A08')
corpora={d.name:list(d.rglob('body.bin'))+list(d.rglob('unc_data.bin')) for d in sorted(Path('extracted/uefi').glob('*.fd.dump'))}
corpora['BC-export']=list(Path('sources/community-2026/bc250-notes').glob('acpi-tables*/*.dat'))
print('image files templates checksummed PCIe_HID _DSM _ROM _PR3 _PS0 _PS3 packed ascii wide guid')
unique={}
for name,files in corpora.items():
 found={};hits={k:set() for k in markers}
 for p in files:
  d=p.read_bytes()
  for k,pat in markers.items():
   if not any(x in d for x in dict(packed=[b"\x0c"+eisa("AMD3000")[:3]],ascii=[b"AMD30"],wide=["AMD30".encode("utf-16le")],guid=[guid.bytes_le,guid.bytes])[k]):continue
   hits[k].update(m.group().hex() for m in pat.finditer(d))
  for m in [m for sig in (b'DSDT',b'SSDT') for m in re.finditer(sig,d)]:
   i=m.start();size=int.from_bytes(d[i+4:i+8],'little')
   if not 36<=size<=len(d)-i or not re.fullmatch(b'[\x00 -~]{14}',d[i+10:i+24]):continue
   b=d[i:i+size];found[hashlib.sha256(b).hexdigest()]=b
 unique.update(found)
 print(name,len(files),len(found),sum(sum(b)%256==0 for b in found.values()),*[sum(b.count(k) for b in found.values()) for k in (positive,b'_DSM',b'_ROM',b'_PR3',b'_PS0',b'_PS3')],*[len(v) for v in hits.values()])
 for k,v in hits.items():
  if v:print('raw',k,sorted(v)[:5])
print('unique',len(unique))
