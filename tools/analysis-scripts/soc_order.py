from pathlib import Path
import struct,uuid,capstone as c
md=c.Cs(c.CS_ARCH_X86,c.CS_MODE_32)
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdSocBl5AriPei/*TE image section/body.bin')):
 if not p.parts[2].startswith(('4700','Robin5')):continue
 d=p.read_bytes()
 b=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 def guid(s):return uuid.UUID(s).bytes_le
 def ptr(x):return struct.pack('<I',x)
 signal=guid('60db76a0-5d55-47bb-970f-34d8d0be369e')
 req=guid('0150f6f3-58e8-407b-b066-df54342d506b')
 desc=d.index(ptr(0x80000010)+ptr(b+d.index(signal)))
 start=d.index(b'\x68'+ptr(b+desc))
 print(p.parts[2],hex(b+start))
 for x in md.disasm(d[start:start+130],b+start):
  print(hex(x.address),x.mnemonic,x.op_str)
  if x.mnemonic=='ret':break
 code=list(md.disasm(d[start:start+100],b+start))
 table=next(int(x.op_str.split(', ')[1],16) for x in code if x.mnemonic=='mov' and x.op_str.startswith('ebx, 0x'))
 entries=struct.unpack_from('<13I',d,table-b)
 idx=entries.index(b+d.index(req))
 calls=[x.address for x in code if x.mnemonic=='call' and '+ 0x18]' in x.op_str]
 assert len(calls)==2 and idx==6 and any(x.op_str.endswith(', 0xd') for x in code)
 print('ORDER',p.parts[2],*map(hex,calls),'table',hex(table),'index',idx)
