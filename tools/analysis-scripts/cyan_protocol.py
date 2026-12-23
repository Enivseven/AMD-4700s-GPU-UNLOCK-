from pathlib import Path
import uuid,struct,re
root=Path('extracted/uefi')
g=next(root.glob('4700s-c03*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')).read_bytes()[0x5860:0x5870]
print(uuid.UUID(bytes_le=g))
for folder in sorted(root.glob('*.dump')):
 if '4800' in folder.name:continue
 for p in sorted(folder.glob('**/*PE32 image section/body.bin')):
  d=p.read_bytes()
  if g not in d:continue
  refs=[]
  for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',d):
   i=m.start()
   if i+7+struct.unpack_from('<i',d,i+3)[0]==d.index(g):refs.append(hex(i))
  print(folder.name,p.parent.parent.name,hex(d.index(g)),refs)
  if refs and folder.name.startswith(('4700s-c03','Robin5')):
   import subprocess
   out=subprocess.run(['objdump','-d','-Mintel',str(p)],capture_output=True,check=True).stdout
   Path('disassembly',folder.name.split('--')[0]+'-'+p.parent.parent.name.split(' ')[1]+'-protocol.asm').write_bytes(out)
