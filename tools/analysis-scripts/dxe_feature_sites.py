"""Enumerate x64 immediate feature-token users, including tail calls."""
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
import re,struct,hashlib
cs=Cs(CS_ARCH_X86,CS_MODE_64)
seen=set()
for root in sorted(Path('extracted/uefi').glob('*.dump')):
 if '4800S' in root.name:continue
 smu=next(root.glob('**/*AmdNbioSmuV10Dxe/*image section/body.bin')).read_bytes()
 i=smu.index(bytes.fromhex('ff501889442430e8'))-5
 tokens=tuple(struct.unpack_from('<I',smu,i+j)[0] for j in (1,18))
 for path in root.glob('**/*PE32 image section/body.bin'):
  d=path.read_bytes()
  if d[:2]!=b'MZ' or d[struct.unpack_from('<I',d,60)[0]+4:][:2]!=b'\x64\x86':continue
  key=(hashlib.sha256(d).digest(),tokens)
  if key in seen:continue
  seen.add(key)
  for t in tokens:
   for m in re.finditer(b'[\xb9\xba]'+re.escape(struct.pack('<I',t)),d):
    if m.start() and 0x41<=d[m.start()-1]<=0x4f and d[m.start()-1]&1:continue
    for a in list(cs.disasm(d[m.start():m.start()+56],m.start()))[1:]:
     if a.mnemonic in ('call','jmp'):
      print(root.name[:10],path.parents[1].name,hex(t),hex(m.start()),hex(a.address),a.mnemonic,a.op_str)
      break
     if a.mnemonic.startswith('ret'):break
print('unique image/token pairs',len(seen))
