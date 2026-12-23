"""Compare active table reads near literal loads. Static pattern screen only."""
import json,struct,re
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def val(pc):
  assert ops[pc].startswith('l32r ')
  return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 x,=[a for a,s in ops.items() if s=="ssi f3, a9, 0x278"]
 raw=val(x-47)+0x138
 print(p.name,hex(raw),hex(val(x-41)),[tuple(hex(y) for y in struct.unpack_from("<III",d,val(x-z))) for z in (72,66)])
 assert val(x-41)==0x3e000000 and ops[x-14]=="extui a11, a11, 0xc, 0xc"
 for i,z in enumerate((72,66)): assert struct.unpack_from("<III",d,val(x-z))==((0x1159834,0x11598c4)[i],raw+128*i,128)
 indices=bytes(i for i in range(64) if i%32 in (*range(1,9),*range(16,24)))
 print("index list offset",d.find(indices))
 if not p.name.startswith('bc'):continue
 k=val(0x25812)+128
 print(hex(k),list(d[k:k+32]),hex(val(0x25815)))
 for x in [0x25786,0x25789,0x2578c,0x2579e]:print(hex(val(x)),struct.unpack('<f',struct.pack('<I',val(x))))
 print([hex(pc) for pc in ops if ops[pc].startswith('l32r ') and val(pc)==val(0x25786)])
 for pc in (0x2576d,0x25773):
  v=val(pc)
  print(hex(v),[hex(i) for i in struct.unpack_from('<8I',d,v)])
 assert d[k:k+32]==indices and val(0x2579e)+0x1fc==raw+256
 assert val(0x25815)+8==struct.unpack_from('<I',d,0x117f8)[0]
 more=d[0x10898+248:0x10898+312]
 print('next group',list(more),len(set(more)))
