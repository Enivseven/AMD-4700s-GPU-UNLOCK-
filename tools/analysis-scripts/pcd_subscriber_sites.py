"""Bounded search of PE32 protocol clients for registration slots."""
from pathlib import Path
import struct,uuid,re,hashlib
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
cs=Cs(CS_ARCH_X86,CS_MODE_64)
seen=set()
for r in sorted(Path('extracted/uefi').glob('*.dump')):
 if '4800S' in r.name:continue
 p=next(r.glob('**/*PcdDxe/2 PE32 image section/body.bin')).read_bytes()
 for i,base in [(0x34c,0x2600),(0x35a,0x25f0),(0x339,0x2790),(0x353,0x2690)]:
  assert i+7+struct.unpack_from('<i',p,i+3)[0]==base
 for offset,slot in [(0x2600,0x70),(0x25f0,0xd8)]:
  guid=p[offset:offset+16]
  clients=0
  for path in r.glob('**/*PE32 image section/body.bin'):
   d=path.read_bytes()
   if guid not in d or d[:2]!=b'MZ':continue
   clients+=1
   key=(slot,hashlib.sha256(d).digest())
   if key in seen:continue
   seen.add(key)
   pe=struct.unpack_from('<I',d,60)[0]
   assert d[pe+4:pe+6]==b'\x64\x86'
   for j in range(struct.unpack_from('<H',d,pe+6)[0]):
    sh=pe+24+struct.unpack_from('<H',d,pe+20)[0]+40*j
    if not struct.unpack_from('<I',d,sh+36)[0]&0x20000000:continue
    size,start=struct.unpack_from('<II',d,sh+16)
    sig=b'\xd8\0\0\0' if slot==216 else b'\x70'
    for m in re.finditer(sig,d[start:start+size]):
     end=start+m.end()
     for i in range(end-len(sig)-4,end-len(sig)-1):
      if d[i] not in (0xff,0x8b):continue
      a=next(cs.disasm(d[i:end],i),None)
      if a and a.size==end-i and a.mnemonic in ('call','jmp','mov') and f'+ {slot:#x}]' in a.op_str:
       print('site',hex(slot),path.parents[1].name,hex(i),a.mnemonic,a.op_str,d[i-15:i].hex())
  print('coverage',r.name,uuid.UUID(bytes_le=guid),clients)
print('unique client-slot pairs',len(seen))
