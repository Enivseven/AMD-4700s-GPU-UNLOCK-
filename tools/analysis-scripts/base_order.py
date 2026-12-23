from pathlib import Path
import struct,uuid,capstone as c
md=c.Cs(c.CS_ARCH_X86,c.CS_MODE_32)
def ptr(x):return struct.pack('<I',x)
for folder in sorted(Path('extracted/uefi').glob('*.dump')):
 if not folder.name.startswith(('4700','Robin5')):continue
 for key,guid,consumer in [('Base','556e2ead-b0a2-43d9-a8f2-f33685aa21ba','Pcie'),('Pcie','5af9cd51-36ee-4bab-b414-aaa0541c5b38','Gfx')]:
  g=uuid.UUID(guid).bytes_le
  dep=next(folder.glob('**/*AmdNbio'+consumer+'ARIPei/*PEI dependency section/body.bin')).read_bytes()
  terms=[]
  while dep[:1]==b"\x02":terms.append(dep[1:17]);dep=dep[17:]
  assert g in terms and dep==bytes([3])*(len(terms)-1)+bytes([8])
  d=next(folder.glob('**/*AmdNbio'+key+'ARIPei/*TE image section/body.bin')).read_bytes()
  b=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
  desc=d.index(ptr(b+d.index(g)),d.index(g))-4
  print(folder.name,key,hex(b+desc),d[desc-24:desc+12].hex(' ',4))
  for k in range(10):
   ref=d.find(ptr(b+desc-12*k))
   if ref>=0:print('ref',k,hex(b+ref),d[ref-2:ref+18].hex())
  if key=='Base':
   start=d.index(bytes.fromhex('6683784e06'))
   for x in md.disasm(d[start:start+110],b+start):print(hex(x.address),x.mnemonic,x.op_str)
  assert d[desc:desc+4]==ptr(0x80000010)
  if key=='Base':
   pub=d.index(b'\x68'+ptr(b+desc)+bytes.fromhex('50ff5118'))
   assert start<pub<start+110
  else:
   assert d[desc-12:desc-8]==ptr(16)
   pub=d.index(b'\x68'+ptr(b+desc-12)+bytes.fromhex('56ff5018'))
  print('verified',key,hex(b+pub+6),consumer)
