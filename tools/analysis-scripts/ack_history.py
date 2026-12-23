"""Model request and observed samples independently. No device I/O."""
from pathlib import Path
root=Path('logs/xtensa')
for file,start in [('robin3-init',0x29fdb),('bc250-smu0587-body',0x2a31b)]:
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in (root/(file+'.instructions.tsv')).read_text().splitlines()[1:])}
 assert ops[start-36]=='movi.n a4, 0x1'
 assert [ops[start+i*3] for i in range(7)]==['l32i a2, a3, 0x234','or a2, a2, a4','memw','s32i a2, a3, 0x234','memw','l32i a12, a3, 0x234',f'bbci a12, 0x1, 0x{start+12:08x}']
 print(file,hex(start),'initial/write/observed/exit iteration')
 for initial in [0,1,2,3,0xffffffff]:
  for observed in [(initial,), (0,2), (3,), (0xffffffff,)]:
   print(hex(initial),hex(initial|1),tuple(map(hex,observed)),next((n for n,x in enumerate(observed,1) if x&2),'still waiting'))
