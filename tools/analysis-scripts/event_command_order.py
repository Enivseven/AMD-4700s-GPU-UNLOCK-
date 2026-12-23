"""Compare slot-zero direct call order under normal return assumptions."""
from pathlib import Path
import struct,json
root=Path('logs/xtensa')
for name,cb in [('bc250-smu0587-body',0x1fc50),('robin3-init',0x1fa70),('prox4800-events',0x27a08)]:
 prox=name.startswith('prox')
 d=(Path(json.loads(next(root.glob('bc*-queues.json')).read_text())['file']) if name.startswith('bc') else Path('extracted/smu/comparison/'+name.split('-')[0]+'.body.bin')).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in (root/(name+'.instructions.tsv')).read_text().splitlines()[1:])}
 def target(i):return int(ops[i].split()[-1],16)
 def lit(i):return struct.unpack_from('<I',d,target(i))[0]
 def call(i):
  assert ops[i].startswith('call8 ')
  return target(i)
 first=cb+(3 if prox else 17)
 restore=call(first)
 walker=call(cb+(11 if prox else 37))
 tab=lit(first+3)
 assert d[tab:tab+2]==bytes([11,0])
 cmd=walker+49
 assert ops[walker+6]=='movi.n a4, 0xb'
 assert ops[cmd-20]=='movi.n a10, 0x2'
 assert ops[cmd-10]==f'bnez.n a8, 0x{cmd+6:08x}' and ops[cmd-8]==f'bne a10, a4, 0x{cmd+6:08x}'
 assert ops[cmd-2]=='movi.n a12, 0x1'
 helper=call(cmd)
 assert ops[helper+13]=='movi.n a10, 0x8'
 guard=call(cmd-18)
 print(name,hex(cb),'restore',hex(restore),'walker',hex(walker),'first',d[tab:tab+3].hex(),'cmd8',hex(cmd),'guard',hex(lit(guard+3)+target(guard+17)))
 if prox:continue
 assert ops[restore+36]==f'bnei a10, 0x2, 0x{restore+47:08x}'
 assert ops[restore+45]=='retw.n'
 ack=call(restore+228)
 assert ops[ack+57]==f'bbci a12, 0x1, 0x{ack+51:08x}'
 assert ops[restore+288]=='movi.n a10, 0x2'
 assert ops[call(restore+290)+6]=='s8i a2, a3, 0x2'
 assert ops[restore+333]=='retw.n'
 print('early return',hex(restore+45),'full path poll',hex(ack+57),'state2 call',hex(restore+290),'return',hex(restore+333))
 # Recovered direct call closure, excluding indirect and unresolved targets.
 entries={}
 for pc,s in sorted(ops.items()):
  if s.startswith('entry '): owner=pc;entries[pc]=[]
  elif s.startswith('call8 ') and entries:entries[owner].append(target(pc))
 seen=set();todo=[restore]
 while todo:
  fn=todo.pop()
  if fn in seen:continue
  seen.add(fn);todo.extend(entries.get(fn,[]))
 assert helper not in seen and walker not in seen
 print('direct restore closure',len(seen),'missing entries',len(seen-entries.keys()))
