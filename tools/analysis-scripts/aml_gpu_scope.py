"""Compare complete AML Device packages with the community BC DSDT and DSL."""
from pathlib import Path
import re,hashlib
def devices(b):
 for hit in re.finditer(rb'\x5b\x82',b):
  a=hit.end()
  n=b[a]>>6
  length=b[a]&(15 if n else 63)
  for j in range(n):length+=b[a+1+j]<<(4+8*j)
  k=a+n+1
  if k+4<=a+length<=len(b):yield b[k:k+4],b[k:a+length]
def get(b,name):
 rows=[pkg for key,pkg in devices(b) if key==name]
 return rows[0] if len(rows)==1 else b''
ref=Path('sources/community-2026/bc250-notes/acpi-tables/DSDT.dat').read_bytes()
assert sum(ref)%256==0
def check(b,label):
 sata=get(b,b'SATA')
 gp=get(b,b'GP17')
 v=get(gp,b'VGA_')
 h=lambda x:hashlib.sha256(x).hexdigest()[:12] if x else '-'
 print(label,h(sata),h(gp),h(v),[b.count(x)-sata.count(x) for x in (b'_PS0',b'_PS3')],v[:42].hex())
 assert v==get(get(ref,b'GP17'),b'VGA_') and len(v)==270
 assert sata==get(ref,b'SATA') and all(b.count(k)==sata.count(k)==6 for k in (b'_PS0',b'_PS3'))
 assert gp.startswith(b'GP17\x08_ADR\x0c\x01\0\x08\0')
 apsp=get(gp,b'APSP')
 idx=apsp.index(b'PSPB\x0c')+5
 print('APSP',label,'PNP0C02',b'_HID\x0cA\xd0\x0c\x02' in apsp,hex(int.from_bytes(apsp[idx:idx+4],'little')))
check(ref,'BC-export')
for folder in sorted(Path('extracted/uefi').glob('*.fd.dump')):
 found=set()
 for p in folder.rglob('body.bin'):
  with p.open('rb') as f:
   if f.read(4)!=b'DSDT':continue
  b=p.read_bytes()
  if int.from_bytes(b[4:8],'little')<=len(b):
   b=b[:int.from_bytes(b[4:8],'little')]
   if sum(b)%256==0:found.add(b)
 for b in found:check(b,folder.name)
 if not found:print('absent',folder.name)
