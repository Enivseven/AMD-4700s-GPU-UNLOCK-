from pathlib import Path
import struct
import capstone as c
md=c.Cs(c.CS_ARCH_X86,c.CS_MODE_64)
md.detail=True
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')):
 d=p.read_bytes()
 target=d.index(bytes.fromhex('81cbb800000083e5fc'))-0x29
 pe=int.from_bytes(d[60:64],'little')
 table=pe+24+int.from_bytes(d[pe+20:pe+22],'little')
 size,va,raw,off=struct.unpack_from('<IIII',d,table+8)
 assert va==off
 print(p.parts[2],hex(target))
 sites=[]
 for i in range(off,off+size-5):
  if d[i] not in (232,233) or i+5+struct.unpack_from('<i',d,i+1)[0]!=target:continue
  print(hex(i),d[i-26:i].hex())
  sites.append(i)
 if '4800S' not in str(p):
  assert len(sites)==7
  a,z=sites[3]-0x32,sites[4]-0x34
  loc=d.index(struct.pack('<Q',a))
  assert d[loc+16:loc+24]==struct.pack('<Q',z)
  print('methods',hex(a),hex(z),hex(loc))
