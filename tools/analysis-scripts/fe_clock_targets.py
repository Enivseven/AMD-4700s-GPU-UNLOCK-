"""Decode FE companion reads and stores in the startup path."""
from pathlib import Path
import struct,json,re
from smu_literal_paths import trace
for p in sorted(Path('logs/xtensa').glob('*-queues.json'))+[None]:
 d=Path('extracted/smu/comparison/robin3.body.bin').read_bytes() if p is None else Path(json.loads(p.read_text())['file']).read_bytes()
 rows=[l.split('\t') for l in (Path('logs/xtensa/robin3-init.instructions.tsv') if p is None else p.with_name(p.stem.replace('-queues','-body.instructions.tsv'))).read_text().splitlines()[1:]]
 ops={int(a,16):s for a,n,s in rows};sizes={int(a,16):int(n) for a,n,s in rows}
 def lit(i):return struct.unpack_from('<I',d,int(ops[i].split()[-1],16))[0]
 site,=[k for k,s in ops.items() if s=='call8 0x00001070']
 call,=[k for k,s in ops.items() if s==f'call8 0x{site-15:08x}']
 assert ops[call-2]=='movi.n a10, 0x1' and ops[call-26]==f'beqi a11, 0x2, 0x{call-2:08x}'
 pc=site+3;r={};writes=[];reads=[]
 while ops[pc]!='retw.n':
  s=ops[pc]
  if s.startswith('l32r '):r[s.split()[1][:-1]]=lit(pc)
  elif s!='memw':
   ins,reg,base,off=s.replace(',','').split()
   dest=r[base]+int(off,16)
   if ins.startswith('s32i'):
    assert reg=='a2';writes.append(dest)
   else:
    assert ins.startswith('l32i');reads.append(dest);r.pop(reg,None)
  pc+=sizes[pc]
 assert reads[0]==lit(site-5)+0x1100000
 print(p.stem if p else 'Robin3',hex(call),'reads',*map(hex,reads),'writes',*map(hex,writes))
 for addr,k,_,s in sorted(trace([0x115f974,0x115b27c],ops,sizes,lit)):
  print(hex(addr),hex(k),s)
 hits=trace([0x115f974],ops,sizes,lit)
 zero,=[pc for _,pc,_,s in hits if s.startswith('s32i a14,')]
 assert ops[zero-5]=='movi.n a14, 0x0'
 restore=int(ops[call-11].split()[-1],16)
 step=max(k for k in ops if k<zero and ops[k].startswith('entry '))
 assert ops[restore+211]==f'call8 0x{step:08x}'
 assert (0x115f974 in writes)==(p is None or p.name.startswith('bc'))
 print('literal counts',[(hex(x),d.count(struct.pack('<I',x))) for x in [0x115f974,0x5f974,0x17e5d]])
