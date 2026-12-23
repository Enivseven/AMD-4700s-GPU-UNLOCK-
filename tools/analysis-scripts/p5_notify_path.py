from pathlib import Path
import struct,uuid,capstone as c
root=Path('extracted/uefi')
g=uuid.UUID('60db76a0-5d55-47bb-970f-34d8d0be369e').bytes_le
md=c.Cs(c.CS_ARCH_X86,c.CS_MODE_32)
for p in sorted(root.glob('Robin5*.dump/**/*TE image section/body.bin')):
 d=p.read_bytes()
 if g not in d:continue
 base=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 entry=base+40-int.from_bytes(d[6:8],'little')+int.from_bytes(d[8:12],'little')
 print(p.parent.parent.name,hex(entry),hex(base+d.index(g)))
 def show(a,n):
  for x in md.disasm(d[a-base:][:n],a):
   print(hex(x.address),x.mnemonic,x.op_str)
   if x.mnemonic=='ret':break
 if "CpuSetAgesaPcd" in str(p):
  for off in range(d.index(g)+80,d.index(g)+92,12):
   flags,ptr,target=struct.unpack_from("<III",d,off)
   print(hex(base+off),hex(flags),uuid.UUID(bytes_le=d[ptr-base:][:16]) if base<=ptr<base+len(d)-16 else "-",hex(target))
  show(entry,120)
 if "CbsBasePei" not in str(p):continue
 show(entry,100)
 show(0x9eba69c,80)
for folder in sorted(root.glob('*.dump')):
 if not folder.name.startswith(('4700','Robin5')):continue
 print(folder.name,[p.parent.parent.name for p in folder.glob('**/body.bin') if p.stat().st_size<2000000 and g in p.read_bytes() and 'section' in p.parent.name and 'Volume' not in p.parent.name])
for pattern in ('Robin5*','4700*'):
 for p in sorted(root.glob(pattern+'.dump/**/*TE image section/body.bin')):
  if not any(k in str(p) for k in ('AmdSocBl5','CpuSetAgesa')):continue
  d=p.read_bytes()
  base=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
  import re
  for m in re.finditer(re.escape(struct.pack('<I',base+d.index(g))),d):
   j=m.start()
   ref=d.find(struct.pack('<I',base+j-4))
   print(p.relative_to(root).parts[0],p.parent.parent.name,hex(base+j-4), d[j-4:j+8].hex(' ',4),hex(ref+base) if ref>=0 else 'no direct ref')
   if ref>0 and 'SocBl5' in str(p) and ('Robin5' in str(p) or 'c03' in str(p)):show(base+ref-1,31)
