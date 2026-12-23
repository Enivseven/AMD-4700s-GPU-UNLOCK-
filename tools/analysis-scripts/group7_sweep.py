"""Evaluate the eight-group cleanup loop using static selector bytes."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def lit(pc):return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 fn,=[i-8 for i,s in ops.items() if s=='addx8 a7, a2, a2' and ops.get(i+6)=='l8ui a8, a7, 0x14']
 sw=fn+0xa4
 table=lit(sw+15)+0x74
 assert table==lit(fn+3)+0x240
 code=[s for i,s in ops.items() if sw<=i<=sw+96]
 if 'reference' not in globals():reference=code
 import re
 norm=lambda seq:[re.sub(r'0x[0-9a-f]{8}', '@',s) for s in seq]
 assert norm(code)==norm(reference) and ops[sw+88]==f'call8 0x{fn:08x}'
 rows=[d[table+i*28:table+i*28+28] for i in range(27)]
 assert [i for i,r in enumerate(rows) if r[0]==7]==[25,26]
 keep={r[0] for r in rows if r[2] and not r[24]}
 raw=[hex(i) for i in range(len(d)-2) if d[i]&63==37 and (i&~3)+4+4*((int.from_bytes(d[i:i+3],'little')>>6)^0x20000)-0x80000==sw]
 print(p.stem,hex(sw),'calls',raw,'ptr',d.count(struct.pack('<I',sw)),'skip',sorted(keep),'25/26',[(r[2],r[24]) for r in rows[25:]])
 addr=d.index(struct.pack('<I',sw))
 print(hex(addr),[hex(i) for i,s in ops.items() if s.startswith('l32r ') and int(s.split()[-1],16)==addr],*[hex(x) for x in struct.unpack_from('<9I',d,addr-16)])
 base=lit(next(i for i,s in ops.items() if s=='l32i a8, a4, 0x110')-0xa2)
 assert ops[sw+111]=='movi.n a10, 0x19' and lit(sw+113)==sw and ops[sw+116]=='call8 0x0001b1e4'
 print('feature',[(i,hex(x)) for i,x in enumerate(struct.unpack_from('<128I',d,base+16)) if x in (sw+108,sw+124)])
 restore,=[i for i,s in ops.items() if s=='movi.n a2, 0x19' and ops.get(i+2)=='movi.n a6, 0x1b' and ops.get(i+4)=='l32i a12, a3, 0x90']
 assert lit(restore-3)+0x7e==table+25*28+2
 assert ops[restore+21]=='extui a13, a13, 0x14, 0x7' and ops[restore+27]=='s8i a13, a3, 0x7e'
 print('restore',hex(restore),[hex(0x1100000+struct.unpack_from('<I',r,20)[0]+36) for r in rows[25:]])
