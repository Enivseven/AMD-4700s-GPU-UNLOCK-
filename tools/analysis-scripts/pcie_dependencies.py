from pathlib import Path
import struct,uuid,re
root=Path('extracted/uefi')
def deps(d):
 while d[:1]==b'\x02':
  yield d[1:17]
  d=d[17:]
 assert d.rstrip(b'\x08').strip(b'\x03')==b''
def u(g):return str(uuid.UUID(bytes_le=g))
def ptr(x):return struct.pack('<I',x)
for folder in sorted(root.glob('*.dump')):
 if not folder.name.startswith(('4700','Robin5')):continue
 print(folder.name)
 pp=list(folder.glob('**/*TE image section/body.bin'))
 goals=list(deps(next(folder.glob('**/*AmdNbioPcieARIPei/*PEI dependency section/body.bin')).read_bytes()))
 for g in goals:
  print(u(g))
  for p in pp:
   d=p.read_bytes()
   if g not in d:continue
   b=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
   if g!=goals[-1]:print(" hit",p.parent.parent.name,hex(b+d.index(g)),[hex(b+r.start()) for r in re.finditer(re.escape(ptr(b+d.index(g))),d)])
   for m in re.finditer(re.escape(ptr(b+d.index(g))),d):
    i=m.start()-4
    if d[i:i+4] not in [ptr(16),ptr(0x80000010)]:continue
    refs=[hex(b+r.start()) for r in re.finditer(re.escape(ptr(b+i)),d)]
    print(' ',p.parent.parent.name,hex(b+i),refs)
