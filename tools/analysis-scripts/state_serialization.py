"""Static mask argument and state ordering checks across SMU families."""
from pathlib import Path
import struct,json
root=Path('logs/xtensa')
for q in sorted(root.glob('*-queues.json'))+[None]:
 if q:
  j=json.loads(q.read_text());d=Path(j['file']).read_bytes()
  name=q.stem;src=q.with_name(name.replace('-queues','-body.instructions.tsv'))
  acquire,release=0x2268,0x231c
 else:
  name='prox4800';src=root/'prox4800-states.instructions.tsv'
  d=Path('extracted/smu/comparison/prox4800.body.bin').read_bytes()
  acquire,release=0x201c,0x20b8
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in src.read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def target(i):return int(ops[i].split()[-1],16)
 setter=target(target(word(j['queue_table_raw'][5]+8*20)+3)+20) if q else 0x27f80
 calls=sorted(i for i,s in ops.items() if s==f'call8 0x{setter:08x}')
 def state(i):return target(0x2806a if i==0x28071 and not q else i-2)
 assert [state(i) for i in calls]==[3,0,1,2]
 print(name)
 for first,last in [calls[:2],calls[2:]]:
  start=max(i for i,s in ops.items() if i<first and s.startswith('entry '))
  stop=min(i for i,s in ops.items() if i>last and s.startswith('entry ')) if q else (0x280b4 if first==calls[0] else 0x281d4)
  events=[]
  for i,s in sorted(ops.items()):
   if not start<=i<stop:continue
   if i in calls:events.append('state'+str(state(i)))
   if s.startswith('call8 ') and target(i) in (acquire,release):
    load=max(a for a in range(i-20,i) if ops.get(a,'').startswith('l32r a10,'))
    assert not any(ops.get(a,'').startswith('call') for a in range(load+1,i))
    events.append(('+' if target(i)==acquire else '-')+hex(word(target(load))))
  print(hex(start),*events)
  assert events[0][0]=='+' and events[-1]=='-'+events[0][1:]
 if q:
  assert word(0xd00)+0x68==word(0xd20)+0x64
  assert ops[0x2293]=='bany 0x000022a1, a10, a2' and ops[0x22b3]=='s32i.n a2, a9, 0x30'
  print('shared mask',hex(word(0xd00)+0x68))
  assert ops[0x2299]=='s32i a15, a3, 0x68' and ops[0x2355]=='s32i a9, a5, 0x64'
 else:
  assert ops[0x203a]=='bany 0x00002047, a10, a2' and ops[0x2054]=='s32i.n a2, a12, 0x30'
  assert ops[0x2040]=='s32i.n a9, a3, 0x28' and ops[0x20e4]=='s32i.n a9, a3, 0x28'
  print('shared mask',hex(word(0xc90)+0x28))
