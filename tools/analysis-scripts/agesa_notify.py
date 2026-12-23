from pathlib import Path
import struct,uuid,capstone as c
root=Path('extracted/uefi')
g=uuid.UUID('60db76a0-5d55-47bb-970f-34d8d0be369e').bytes_le
md=c.Cs(c.CS_ARCH_X86,c.CS_MODE_32)
for name in ['4700s-c'+v for v in ['03','06','07','08','09','0a']]+['Robin5']:
 for key in ['CpuSetAgesaPcd','CbsBasePei','AmdSocBl5AriPei','AmdNbioGfxARIPei','AmdNbioBaseARIPei']:
  for p in root.glob(name+'*.dump/**/*'+key+'/*TE image section/body.bin'):
   print(name,key,[(q.name,q.joinpath('body.bin').read_bytes().hex()) for q in p.parent.parent.iterdir() if q.is_dir() and 'dep' in q.name.lower()])
   if key!='CpuSetAgesaPcd':continue
   d=p.read_bytes()
   base=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
   j=d.index(struct.pack('<I',base+d.index(g)))
   cb=struct.unpack_from('<I',d,j+4)[0]
   with open('disassembly/'+name+'-cpu-callback.txt','w') as f:
    for x in md.disasm(d[cb-base:],cb):
     print(hex(x.address),x.mnemonic,x.op_str,file=f)
   if key!='CpuSetAgesaPcd':continue
   lines=Path('disassembly/'+name+'-cpu-callback.txt').read_text().splitlines()
   setters=[lines[i-1] for i,l in enumerate(lines) if 'call dword ptr [eax + 0x3c]' in l]
   print(name,'Set8',setters)
p=next(root.glob('Robin5*.dump/**/*CbsBasePei/*TE image section/body.bin'))
d=p.read_bytes()
base=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
flags,ptr,method=struct.unpack_from('<III',d,0x9ecdf60-base)
guid=d[ptr-base:][:16]
print('CbsBasePei installed descriptor',hex(flags),uuid.UUID(bytes_le=guid),hex(method))
for p in root.glob('Robin5*.dump/**/*PEI dependency section/body.bin'):
 if guid in p.read_bytes():print('depends',p.parent.parent.name)
for p in root.glob('Robin5*.dump/**/*TE image section/body.bin'):
 d=p.read_bytes()
 if guid not in d:continue
 base=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 off=d.index(guid)
 desc=struct.pack('<II',0x80000010,base+off)
 if desc in d:
  va=base+d.index(desc)
  print('provider',p.parent.parent.name,hex(va),'literal references',d.count(struct.pack('<I',va)))
