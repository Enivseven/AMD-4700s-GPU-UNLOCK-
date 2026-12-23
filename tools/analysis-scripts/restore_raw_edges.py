"""Enumerate raw control-transfer candidates including unaligned byte windows."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json'))+[None]:
 if q:
  name=q.stem.split('-')[0]
  d=Path(json.loads(q.read_text())['file']).read_bytes()
  f=q.with_name(q.stem.replace('-queues','-body.instructions.tsv'))
 else:
  name='robin3'
  d=Path('extracted/smu/comparison/robin3.body.bin').read_bytes()
  f=p/'robin3-init.instructions.tsv'
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in f.read_text().splitlines()[1:])}
 setter=dict(board=0x27dcc,c03=0x27cfc,c06=0x27e74,c07=0x27e6c,c0a=0x280e4,bc250=0x2a038,robin3=0x29cf8)[name]
 restore=dict(bc250=0x2a184,board=0x27efc,c03=0x27e2c,c06=0x27f8c,c07=0x27f84,c0a=0x281fc,robin3=0x29e44)[name]
 targets={'setter':setter,'save':setter+12,'restore':restore}
 if name in ('bc250','robin3'):
  for k,a in dict(handshake=0x2a2f4,credit=0x2a344,snapshot=0x2a68c,timing=0x2a9d4,transition=0x2a978).items():
   targets[k]=a+restore-0x2a184
 edges={a:[] for a in targets.values()}
 for i,c in enumerate(d[:-2]):
  if c&15!=5 and c&63!=6:continue
  delta=((int.from_bytes(d[i:i+3],'little')>>6)^131072)-131072
  call=c&15==5
  dst=(i&~3)+4+4*delta if call else i+4+delta
  if dst not in edges:continue
  op='call'+str((c>>4&3)*4) if call else 'j'
  valid=ops.get(i)==f'{op} 0x{dst:08x}'
  edges[dst].append(f'{i:x}/{op}'+('' if valid else '?'))
 for label,a in targets.items():
  assert d[a]==0x36,(name,label,hex(a))
  ptr=struct.pack('<I',a)
  refs=[];i=d.find(ptr)
  while i>=0:
   refs.append(hex(i));i=d.find(ptr,i+1)
  print(name,label,hex(a),*edges[a],'ptr',','.join(refs) or '-')
 if name in ('bc250','robin3'):
  getter=0x2e4c4 if q else 0x2e184
  i=getter+3
  pool=((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536)
  guard=struct.unpack_from('<I',d,pool)[0]+4
  assert d[getter+6:getter+10]==bytes.fromhex('28121df0')
  print(name,'guard',hex(guard),'initial word',struct.unpack_from('<I',d,guard)[0])
 assert all('?' not in x for vals in edges.values() for x in vals)
