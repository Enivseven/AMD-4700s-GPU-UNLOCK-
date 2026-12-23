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
  if key!='Base':continue
  for delta in (24,12):
   flags,addr,cb=struct.unpack_from('<III',d,desc+delta)
   assert ptr(b+desc+delta)+bytes.fromhex('56ff5024') in d
   sig=d[addr-b:addr-b+16]
   print(folder.name,hex(flags),uuid.UUID(bytes_le=sig),hex(cb))
   if folder.name.startswith(('4700s-c03','Robin')):
    print([x.parent.parent.name for x in folder.glob('**/*TE image section/body.bin') if sig in x.read_bytes()])
   with open('disassembly/'+folder.name.split('--')[0]+'-base-'+str(delta)+'.asm','w') as f:
    for x in md.disasm(d[cb-b:cb-b+1800],cb):
     print(hex(x.address),x.mnemonic,x.op_str,file=f)
     if x.mnemonic=='ret':break
   todo=[cb]; seen=set(); hits=[]; indirect=set()
   while todo:
    a=todo.pop()
    if a in seen:continue
    assert b<=a<b+len(d)
    x=next(md.disasm(d[a-b:a-b+15],a))
    seen.add(a)
    if x.mnemonic=='push' and x.op_str in ('0x4b' if folder.name.startswith('4700') else '0x82',):
     hits.append(hex(a))
     for z in md.disasm(d[a-b:a-b+14],a,count=3):print(hex(z.address),z.mnemonic,z.op_str)
    if x.mnemonic.startswith('j') or x.mnemonic=='call':
     if x.op_str.startswith('0x'):todo.append(int(x.op_str,16))
     else:indirect.add(x.op_str)
    if x.mnemonic not in ('jmp','ret','int3','ud2'):todo.append(a+x.size)
   print('graph',len(seen),hits,sorted(indirect))
