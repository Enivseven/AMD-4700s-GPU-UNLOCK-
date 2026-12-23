"""Reconstruct selected bank 2 dispatch cases. All event words are synthetic."""
from pathlib import Path
import struct,json
root=Path('logs/xtensa')
for p in sorted(root.glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def target(i):return int(ops[i].split()[-1],16)
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(i):return word(target(i))
 assert ops[0x13e5]=='movi.n a12, 0x2' and ops[0x13f0]=='call8 0x0000116c'
 assert ops[0x13fe]=='l8ui a11, a5, 0x9' and ops[0x1401]=='l32i.n a8, a10, 0x10'
 assert ops[0x1409]=='slli a11, a11, 0x11' and ops[0x1424]=='callx8 a8'
 base=lit(0x1183)
 for idx in [44,45]:
  a=base+20*idx
  page,sub,bit,bank,worker,enabled=struct.unpack_from('<HBBBBB',d,a)
  assert (page,sub,bit,bank,enabled)==(108,62,2 if idx==44 else 5,2,1)
  arg=((d[a+9]<<17)&lit(0x13d6)&~127)|(page<<7)|sub
  sel=(arg>>17)&255
  cb=word(a+16)
  assert ops[cb+16]=='extui a11, a2, 0x11, 0x8'
  dispatch=target(cb+19);six=target(cb+24)
  print(p.stem,idx,hex(cb),hex(arg),sel,hex(dispatch),hex(six))
  assert sel==idx-44 and ops[dispatch+3].startswith('bnez a3,')
  if not p.name.startswith('bc'):
   assert ops[six+3]=='retw.n'
   continue
  assert ops[dispatch+13]=='extui a8, a2, 0x0, 0x1'
  assert ops[six+5].startswith('bbci a2, 0x4,') and word(lit(0x1fd45))==0x1fc50
  assert ops[cb+22]=='mov.n a10, a3' and ops[cb+9]=='l32i a3, a4, 0x240'
  for status in (1,16,17):
   restore=bool(status&1) and not sel
   print(' status',hex(status),'restore callback',restore,'eligible command 8 lists if guard clear',([7] if restore else [])+([6] if status&16 else []))
