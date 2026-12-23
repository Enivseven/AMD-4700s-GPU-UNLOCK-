from pathlib import Path
import runpy,struct
db=runpy.run_path('scripts/audit-smu-feature-pcd.py')['read_db']
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')):
 d=p.read_bytes()
 if b'GfxClkDfll =' not in d:continue
 root=Path(*p.parts[:3])
 if d[0x18a9:0x18ae]==bytes.fromhex('be52010000'):
  reg=0x152;at=0x19c9;mod=0x4e
 elif d[0x15ee:0x15f0]==bytes.fromhex('41bd') and d[0x1606:0x160a]==bytes.fromhex('418d7d01'):
  reg=1+struct.unpack_from('<I',d,0x15f0)[0];at=0x170b;mod=0x4f
 else:
  print('unclassified',root.name);continue
 _,_,_,_,count,_=db(next(root.glob('**/*PcdPeim/*Raw section/body.bin')))
 raw,size,uninit,tab,num,_=db(next(root.glob('**/*PcdDxe/*Raw section/body.bin')))
 for off in (0x3cc,0x3cd,0x44b):
  k=d.index(b'\x88\x81'+struct.pack('<I',off),at)
  assert d[k-11:k-9]==bytes([0x8d,mod]) and d[k-8:k-5]==bytes.fromhex('ff5008')
  tok=reg+struct.unpack_from('b',d,k-9)[0]
  assert 0<tok-count<=num
  ent=struct.unpack_from('<I',raw,tab+4*(tok-count-1))[0]
  assert ent>>24==1 and ent&0xfffff<size+uninit
  val=(raw[:size]+bytes(uninit))[ent&0xfffff]
  print(root.name,hex(k),hex(off),hex(tok),val)
