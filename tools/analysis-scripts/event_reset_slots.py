"""Resolve table reset in both event handlers."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def target(i):return int(ops[i].split()[-1],16)
 def word(i):return struct.unpack_from('<I',d,i)[0]
 cb=word(word(0xbb8)+44*20+16)
 calls=[target(cb+19)+0x70,target(cb+46)+0x6a]
 if p.name.startswith('bc'):calls.extend([0x1fcc0,0x20233])
 assert all(ops[c].startswith('call8 ') and target(target(c)+3)==0x1b204 for c in calls)
 assert target(0x1b210)>22 and ops[0x1b215]=='s32i.n a4, a3, 0x0' and ops[0x1b217]=='addi.n a3, a3, 0x4'
 table=word(target(0x1b20a));stub=word(target(0x1b20d))
 assert d[stub:stub+5]==bytes.fromhex('3641001df0')
 print(p.stem,target(0x1b210),*map(hex,calls),'table',hex(table),'slot22',hex(table+88),'reset target',hex(stub))
