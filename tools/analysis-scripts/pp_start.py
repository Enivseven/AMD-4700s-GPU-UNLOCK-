"""Static reachable call8 sites using instruction successors. No event delivery inferred."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
for q in sorted(p.glob('*-queues.json')):
 name=q.stem.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 event=struct.unpack_from('<I',d,0xb80)[0]
 restore={'bc250':0x2a184,'board':0x27efc,'c03':0x27e2c,'c06':0x27f8c,'c07':0x27f84,'c0a':0x281fc}[name]
 assert ops[0x1ba8][1]=="j 0x00001ba8" and ops[0x1b9b][1].endswith("0x00001ba8")
 assert ops[0x2cdc][1]=="l32r a4, 0x00000d68" and ops[0x2ce1][1]=="callx4 a4"
 assert struct.unpack_from("<I",d,0xd68)[0]==0x2144
 def walk(root,prune=False,stop=None):
  seen=set();todo=[root];unknown=set();indirect=set()
  while todo:
   pc=todo.pop()
   if pc in seen:continue
   seen.add(pc)
   if pc==stop:continue
   if pc not in ops:unknown.add(pc);continue
   n,s=ops[pc];op=s.split()[0]
   if prune and pc==restore+0x24:todo.append(pc+n);continue
   if op.startswith('ret'):continue
   if pc==0x2ce1:todo.extend((0x2144,pc+n));continue
   if s=="call8 0x00001b78":todo.append(0x1b78);continue
   if op=='jx' or op.startswith('callx'):indirect.add(pc)
   if op.startswith(('call','b','loop')) or op=='j':
    target=s.split()[1].rstrip(',') if op in ('bany','bnone','ball','bnall') else s.split()[-1]
    if target.startswith('0x') and op not in ('break','break.n'):todo.append(int(target,16))
   if op not in ('j','jx','break','break.n'):todo.append(pc+n)
  return seen
 reg,=[pc for pc,(n,s) in ops.items() if s=='movi.n a10, 0x12' and ops.get(pc+5,(0,''))[1]=='call8 0x0001b1e4']
 th=max(pc for pc in ops if pc<reg and ops[pc][1].startswith('entry '))
 ptr=d.find(struct.pack('<I',th))
 print(name,hex(th),hex(ptr),[hex(i) for i in struct.unpack_from('<8I',d,ptr-12)])
 if name=='bc250':
  targets={restore,0x2a344,0x2a2f4,0x2b358,0x2b3d4,0x27578,th,0x25764,0x2ae55,0x2afd7}
  for root in [0x1b024,event,restore,0x2a68c,th,0x27578,0x2b358]:
   print(hex(root),[hex(i) for i in sorted(walk(root)&targets)])
  def literal(pc):return struct.unpack_from('<I',d,int(ops[pc][1].split()[-1],16))[0]
  early=walk(restore,stop=0x2a2a6)
  assert {0x2a268,0x2a2a1,0x2a2a6}<=early
  assert not early.intersection({0x2b358,0x2b3d4,0x2ae55,0x2afd7,0x27578})
  assert 0x2b3d4 in walk(restore) and ops[0x2a2b4][1]=='call8 0x0002b0f4'
  assert literal(0x2a25d)+0x3a0==0x1087c
  assert literal(0x2af2f)==0x13400 and literal(0x27605)==literal(0x2b2f7)==0x13200
  assert [ops[x][1] for x in [0x2aae3,0x2aae6,0x2aae8,0x2aaed,0x2ab00,0x2ab0c]]==['addi a9, a2, 0x34','movi.n a11, 0xd','movi.n a10, 0x3','lsiu f4, a9, 0x4','lsiu f1, a9, 0x4','ssi f1, a2, 0x40']
  for name2,offset in [('mode ceiling',0x238),('feedback',0x218)]:
   addr=0x13200+offset
   print(name2,hex(addr),'max input',addr in range(0x13438,0x13444,4),'min input',addr in range(0x13404,0x13438,4))
  print('early indirect',[(hex(k),ops[k][1]) for k in sorted(early) if k in ops and ops[k][1].startswith(('callx','jx'))], 'unknown',len(early-ops.keys()))
  active=literal(0x1bca5)
  rec=literal(0x24a4f)+72*7
  src=literal(0x2aef6)+0xcb
  assert rec==0xf760 and literal(0x2aef9)==rec+8 and src==active+0x44b
  assert literal(0x2b05f)+0x210==rec+24
  assert ops[0x2af02][1]=='ssi f0, a8, 0x10' and ops[0x2af08][1]=='s8i a9, a8, 0xd'
  assert ops[0x24a61][1]=='beqz a8, 0x00024afa' and ops[0x24a67][1]=='bnez a9, 0x00024afa'
  assert ops[0x24af7][1]=='s8i a15, a4, 0x16'
  assert literal(0x2b0ca)+0x1a0==0x1087c and literal(0x2aeee)==literal(0x2b126)==0x2b094
  print('config',hex(src),d[src],'record',hex(rec),'flags',d[rec+21:rec+23].hex(),'initial reported clock',struct.unpack_from('<f',d,0x1087c)[0])
  for root in (0x2aec8,0x2b094,0x2b0b8,0x2b0f4):
   print('writers',hex(root),[hex(k) for k in sorted(walk(root)&{0x2afb0,0x2afc3,0x2b0e2,0x2af02,0x2b067})])
 def base(pc):return struct.unpack_from("<I",d,int(ops[pc][1].split()[-1],16))[0]
 mode,=[pc for pc,(n,s) in ops.items() if s=='movi a3, 0x64' and ops.get(pc+3,(0,''))[1]=='mull a3, a2, a3' and ops.get(pc+11,(0,''))[1]=='addi a2, a2, 0x34']
 active=base(mode+6)
 seq=list(ops)
 for i,k in enumerate(seq):
  s=ops[k][1]
  if not s.startswith('l32r '):continue
  delta=active+0x44b-base(k)
  if not 0<=delta<256:continue
  regname=s.split()[1].rstrip(',')
  for site in seq[i+1:i+16]:
   inst=ops[site][1]
   if inst.startswith(('l8ui ','s8i ')) and inst.endswith(f', {regname}, {hex(delta)}'):print('byte match',name,hex(k),hex(site),inst)
