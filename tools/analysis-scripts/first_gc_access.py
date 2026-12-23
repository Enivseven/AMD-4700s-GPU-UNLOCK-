"""First candidate GC accesses with matched direct calls and returns. Static only."""
from pathlib import Path
import struct,json,re,functools
from startup_flow import accesses
from p5_snapshot_defaults import names
gc=names()
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(p.read_text());d=Path(j['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 sites={pc:(addr,s) for pc,addr,s in accesses(set(ops),ops,d,{}) if addr in gc or 0x1128000<=addr<0x1150000}
 print(p.name,len(sites))
 active=set()
 @functools.lru_cache(None)
 def first(root):
  active.add(root)
  seen=set();todo=[root];hits=set();unknown=set();returns=False
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   seen.add(pc)
   if pc in sites:hits.add(pc);continue
   if pc not in ops:unknown.add(pc);returns=True;continue
   n,s=ops[pc];op=s.split()[0]
   if op.startswith('ret'):returns=True;continue
   if op in ('break','break.n'):continue
   if s=='call8 0x00001b78':continue
   if pc==0x2ce1 and s=='callx4 a4' and struct.unpack_from('<I',d,0xd68)[0]==0x2144:op='call4';s='call4 0x00002144'
   if op=='jx' or op.startswith('callx'):unknown.add(pc);returns=True
   elif op.startswith('call'):
    target=int(s.split()[-1],16)
    if target in active:unknown.add(pc)
    else:
     h,u,r=first(target);hits.update(h);unknown.update(u)
     if not r:continue
   elif op=='j' or op.startswith(('b','loop')):
    todo.extend(int(x,16) for x in re.findall('0x[0-9a-f]{8}',s))
   if op not in ('j','jx'):todo.append(pc+n)
  active.remove(root)
  return hits,unknown,returns
 roots={'event7':struct.unpack_from('<I',d,0xb80)[0],'init':0x1b024}
 for i,start in enumerate(j['queue_table_raw']):
  limit=struct.unpack_from('<H',d,struct.unpack_from('<I',d,0xb84)[0]+252+2*i)[0]
  for msg in range(limit):
   handler=struct.unpack_from('<I',d,start+8*msg)[0]
   if handler:roots[f'Q{i}.{msg:02x}']=handler
 for label,root in roots.items():
  h,u,r=first(root)
  if h or label in ('init','event7'):
   print(label,hex(root),'unknown',len(u),'possible_return',int(r),*[f'{pc:x}/{sites[pc][0]:x}/{sites[pc][1].split()[0]}' for pc in sorted(h)])
 restore={'bc250':0x2a184,'board':0x27efc,'c03':0x27e2c,'c06':0x27f8c,'c07':0x27f84,'c0a':0x281fc}[p.name.split('-')[0]]
 if 'Q3.1b' not in roots:print('Q3.1b absent')
 for label,addr in [('restore',restore),('event',roots['event7']),('mailbox',roots.get('Q3.1b'))]:
  if addr is None:continue
  h,u,r=first(addr)
  print('boundary',label,'first',*[hex(x) for x in h],'unresolved',*[hex(x) for x in sorted(u)])
  if p.name.startswith('bc'):assert h==({0x2a9f3,0x2e55c} if label=='event' else {0x2a9f3})
  else:assert not h
 if p.name.startswith('c03'):
  print('C03 candidate sites',[(hex(k),hex(v[0])) for k,v in sites.items()])
 if p.name.startswith('bc'):
  sites[restore]=(0,'stop')
  first.cache_clear()
  for a in [roots['event7'],0x1e6b0,0x2c44c,0x2b094]:
   h,u,r=first(a)
   print('stop before restore',hex(a),sorted(hex(t) for t in h))
  sites={0x1e574:None,0x2b08b:None,restore:None}
  first.cache_clear()
  assert first(roots['event7'])[0]=={restore,0x1e574}
  assert ops[0x1c571][1]=='beqi a11, 0x2, 0x0001c589'
  assert ops[0x1c580][1]=='call8 0x0002a184'
  assert ops[0x1c5e3][1]=='call8 0x0001e448'
  ops[0x1c571]=(3,'nop')
  first.cache_clear()
  assert first(roots['event7'])[0]=={restore}
  ops[0x1c571]=(3,'beqi a11, 0x2, 0x0001c589')
  print('event7 bypass of restore to 1e574 requires state 2 edge in direct graph')
 sites={pc:(addr,s) for pc,addr,s in accesses(set(ops),ops,d,{}) if addr==0x115abf0 and s.startswith('s32i')}
 assert len(sites)==4
 first.cache_clear()
 for label,addr in [('restore',restore),('mailbox',roots.get('Q3.1b')),('startup',roots['init'])]:
  if not addr:continue
  h,u,r=first(addr)
  print('sideband',label,'writes',*[hex(x) for x in sorted(h)],'unknown',*[hex(x) for x in sorted(u)])
  if label!='startup':
   assert not (set(sorted(sites)[-2:])&h)
 sites={k:sites[k] for k in sorted(sites)[-2:]}
 first.cache_clear()
 h,u,r=first(restore)
 assert not h and not u
 print('whole-word-only restore check',len(h),'unresolved',len(u))
