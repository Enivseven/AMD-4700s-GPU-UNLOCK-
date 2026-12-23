from pathlib import Path
import re,collections
key=bytes.fromhex('0c401310')
hits=collections.Counter()
for folder in ('uefi','psp-uncompressed','smu'):
 n=0
 for p in Path('extracted',folder).rglob('body.bin' if folder=='uefi' else '*'):
  if folder=='uefi' and not p.parent.name.endswith('image section'):continue
  if not p.is_file():continue
  d=p.read_bytes()
  if folder=='uefi' and d[:2] not in (b'MZ',b'VZ'):continue
  n+=1
  for m in re.finditer(key,d):
   i=m.start()
   sig=d[max(0,i-12):i+12].hex()
   hits[(folder,sig)]+=1
   print(p.parts[2],p.parent.parent.name if folder=='uefi' else p.name,hex(i),sig)
 print('COUNT',folder,n)
for k,v in hits.items():print('SIG',*k,v)
for group,pattern in [('4700s-c0a','4700s-c0a'),('bc250-p5','Robin5')]:
 body=next(Path('extracted/uefi').glob(pattern+'*.dump/**/*AmdNbioBaseARIPei/*TE image section/body.bin')).read_bytes()
 for p in Path('extracted/psp-uncompressed',group).rglob('*'):
  if not p.is_file():continue
  d=p.read_bytes()
  if key in d:print('nested',group,p.name,d.count(key),d.count(body))
