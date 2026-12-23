from pathlib import Path
import uuid,struct
for p in sorted(Path('extracted/uefi').glob('Robin5*.dump/**/*TE image section/body.bin')):
 d=p.read_bytes()
 i=d.find(bytes.fromhex('558bec81ecc8080000566a0068b5080000'))
 if i<0:continue
 base=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 ref=lambda v:[hex(j+base) for j in range(len(d)-3) if d[j:j+4]==struct.pack('<I',v)]
 for a in ref(base+i):
  ptr=int(a,16)-8
  flags,guid=struct.unpack_from('<II',d,ptr-base)
  print(p.parent.parent.name,hex(ptr),hex(flags),uuid.UUID(bytes_le=d[guid-base:][:16]),ref(ptr))
  if ref(ptr):
   import capstone as c
   at=int(ref(ptr)[0],16)-1
   for x in c.Cs(c.CS_ARCH_X86,c.CS_MODE_32).disasm(d[at-base:][:40],at):
    print(hex(x.address),x.mnemonic,x.op_str)
