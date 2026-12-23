"""Resolve a paired SMU bit update on the timestamp page across six builds."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def lit(pc):return struct.unpack_from('<I',d,int(ops[pc].split()[-1],16))[0]
 print(p.name)
 for k,s in ops.items():
  if s!='ssl a2' or ops.get(k+3)!='movi.n a4, 0x1' or not ops.get(k+5,'').startswith('l32r a5,'):continue
  if lit(k+5)+0x1f0!=0x115abf0:continue
  print('helper',hex(k-3))
  assert ops[k+0x19]=='s32i a8, a5, 0x1f0' and ops[k+0x2f]=='s32i a9, a5, 0x1f0'
  for pc,t in ops.items():
   if t==f'call8 0x{k-3:08x}':print(hex(pc),[ops[a] for a in range(pc-6,pc) if a in ops])
 from startup_flow import accesses
 pairs={int(a,16):(int(n),s) for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 for pc,addr,s in accesses(set(pairs),pairs,d,{}):
  if addr==0x115abf0: print('access',hex(pc),s)
 writes=[pc for pc,addr,s in accesses(set(pairs),pairs,d,{}) if addr==0x115abf0 and s.startswith('s32i')]
 assert len(writes)==4
 for pc,r,v in zip(writes[-2:],('a7','a6'),(1,0)):
  k=max(a for a,s in ops.items() if a<pc and s.split(' ',1)[-1].startswith(r+',') and not s.startswith(('s8i','s32i','s16i','b')))
  print('whole word source',hex(k),ops[k])
  assert ops[k] in (f'movi {r}, {hex(v)}',f'movi.n {r}, {hex(v)}')
 helper=writes[0]-0x1c
 direct=[a for a,x in enumerate(d[:-2]) if x&63==37 and (a&~3)+4+4*(int.from_bytes(d[a:a+3],'little',signed=True)>>6)==helper]
 assert direct==sorted(pc for pc,s in ops.items() if s==f'call8 0x{helper:08x}')
 print('raw CALL8',len(direct),'pointer count',d.count(struct.pack('<I',helper)))
 if p.name.startswith('bc'):
  r=Path('extracted/smu/comparison/robin3.body.bin').read_bytes()
  t=r.index(d[helper+11:helper+55])-11
  a=t+8
  assert struct.unpack_from('<I',r,((a+3)&~3)+4*(int.from_bytes(r[a+1:a+3],'little')-65536))[0]+0x1f0==0x115abf0
  refs=[a for a,x in enumerate(r[:-2]) if x&63==37 and (a&~3)+4+4*(int.from_bytes(r[a:a+3],'little',signed=True)>>6)==t]
  assert [r[a-4:a] for a in refs]==[d[a-4:a] for a in direct]
  print('Robin3 equivalent',hex(t),[hex(a) for a in refs])
 def entry(a):return max(i for i,s in ops.items() if i<=a and s.startswith('entry '))
 def parent(t):
  site,=[i for i,s in ops.items() if s==f'call8 0x{t:08x}']
  return entry(site)
 def ptrs(t):
  import re
  return [m.start() for m in re.finditer(re.escape(struct.pack('<I',t)),d) if m.start()%4==0]
 a,b=writes[-2:]
 x,y=parent(entry(a)),parent(entry(b))
 ctx=lit(y+3)
 assert ctx==lit(x+3)==lit(entry(b)+3)
 assert ops[a+3]=='s8i a7, a4, 0x3' and ops[b+3]=='s8i a6, a7, 0x3'
 assert ops[y+6]=='l8ui a8, a10, 0x0' and ops[y+9]=='l8ui a9, a10, 0x3'
 print('context',hex(ctx),'callbacks',hex(x),list(map(hex,ptrs(x))),hex(y),list(map(hex,ptrs(y))))
 assert ctx+0x3c in ptrs(x)
 funcs=[entry(i) for i,s in ops.items() if s.startswith('s8i ') and s.endswith(', 0x0') and i>entry(b) and i<entry(b)+0x600 and any(ops[k].startswith('l32r '+s.split(', ')[1]+',') and lit(k)==ctx for k in range(i-15,i) if k in ops)]
 print('flag writers',[(hex(t),list(map(hex,ptrs(t)))) for t in funcs])
 assert ptrs(y)==[ctx-0x208]
 if p.name.startswith('bc'):assert [ptrs(t) for t in funcs]==[[],[]]
 else:
  base=0xcb78 if p.name.startswith('c0a') else 0xcb60
  assert [ptrs(t) for t in funcs]==[[base+22*4],[base+256+22*4]]
 # Compare both paired state transitions, using relative positions from the four calls.
 start=direct[-4]-0x47
 assert [a-start for a in direct[-4:]]==[0x47,0x93,0xe7,0x13b]
 poll=start+0x140
 for off,want,idx in [(0,3,0),(0x4c,3,1),(0x98,0,0),(0xec,0,1)]:
  f=start+off
  base=lit(f+3)
  assert base+0x308==0x2180108+idx*0x400000
  assert ops[f+12]=='l32i a8, a2, 0x308'
  assert ops[f+18]=='srli a8, a8, 0x8'
  c=f+(45 if want else 46)
  assert ops[c]==f'call8 0x{poll:08x}' and ops[c-4]=='movi.n a12, 0x5'
  assert ops[c+3]==f'bnez.n a10, 0x{c+22:08x}' and ops[c+19].endswith('a2, 0x350')
  assert ops[c+22+(0 if want else 7)]==f'movi.n a10, {hex(idx+3)}'
  assert ops[c+24+(0 if want else 7)]==f'movi.n a11, {int(want!=0):#x}'
 assert ops[poll+0x50]=='addi.n a5, a5, 0x1'
 assert ops[poll+0x5f]==f'bgeu a8, a5, 0x{poll+14:08x}'
 print('parallel state wait',hex(poll),'bounded retries with common continuation')
 handlers={e['message_id']:e['handler'] for e in json.loads(p.read_text())['queues'][2]['entries']}
 print('Q2 dispatch',[(hex(k),hex(handlers.get(k) or 0)) for k in (20,21,33)])
 for off in [0x1d4,0x204,0x238]:
  root=start+off
  print(hex(root),[hex(k) for k,v in handlers.items() if v==root])
 for slot,delta,refs in [(20,0x1d4,[(28,0),(34,0x4c)]),(21,0x204,[(30,0x98),(38,0xec)]),(33,0x238,[(33,0x98),(41,0xec)])]:
  root=handlers[slot]
  assert root==start+delta
  for site,target in refs:assert ops[root+site]==f'call8 0x{start+target:08x}'
  assert any(ops.get(i)=='movi.n a11, 0x1' for i in range(root+refs[-1][0]+3,root+refs[-1][0]+10))
 for off,expected in [(0x9,'s32i.n a4, a1, 0x0'),(0x5b,f'bnez.n a12, 0x{poll+0x8d:08x}'),(0x5d,'l32i.n a8, a1, 0x0'),(0x8d,'mov.n a2, a12')]:
  assert ops[poll+off]==expected
