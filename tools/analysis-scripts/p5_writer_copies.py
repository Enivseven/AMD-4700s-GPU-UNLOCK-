from pathlib import Path
import struct
sig=bytes.fromhex('0fb6865d0200003ac3740d506882000000e8')
targets=set()
for p in sorted(Path('extracted/uefi').glob('Robin5*.dump/**/*image section/body.bin')):
 d=p.read_bytes()
 if d[:2] not in (b'VZ',b'MZ') or sig not in d:continue
 i=d.index(sig)
 t=i+22+struct.unpack_from('<i',d,i+18)[0]
 b=d[t:t+23]
 print(p.parent.parent.name,hex(i),hex(t),b.hex())
 targets.add(b[:1]+b[5:])
print('distinct wrappers excluding first call displacement',len(targets))
