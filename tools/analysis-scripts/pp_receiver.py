"""Static Q2 table-zero descriptor and copy layout checks."""
import json,struct
from pathlib import Path
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 j=json.loads(p.read_text());d=Path(j['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(x):return struct.unpack_from('<I',d,x)[0]
 def lit(pc):
  x=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  assert d[pc]&15==1 and int(ops[pc].split()[-1],16)==x
  return word(x)
 h={e['message_id']:e['handler'] for e in j['queues'][2]['entries']}
 a=h[18]
 if p.name.startswith('bc'):continue
 ctx=lit(a+28)-16
 off=68 if p.name.startswith("c0a") else 48
 cb=word(ctx+off)
 assert word(ctx+off+16)==4 and ops[a+(134 if off==68 else 133)]=='callx8 a11'
 assert ops[cb+16]==ops[cb+40]=='movi a12, 0x49c'
 stage,active=lit(cb+13),lit(cb+37)
 copy=int(ops[cb+43].split()[-1],16)
 assert ops[copy+9]=='l32i.n a8, a2, 0x0' and ops[copy+11]=='s32i.n a8, a3, 0x0'
 assert stage-active==0x49c
 print(p.name,'handlers',*[hex(h[k]) for k in (14,13,18)],'descriptor',hex(ctx),'callback',hex(cb),'stage',hex(stage),'active',hex(active),'clock slots',*[hex(active+68+100*i) for i in range(3)])
 gate=int(ops[cb+5].split()[-1],16)
 assert ops[cb+3]=='movi.n a10, 0x8' and ops[cb+8]==f'bnez a10, 0x{cb+93:08x}'
 assert ops[cb+93]=='movi.n a2, 0x1' and ops[cb+95]=='retw.n'
 print(hex(gate),hex(lit(gate+3)),ops[gate+17])
 assert lit(gate+3)==0x31ffe00
 assert [ops[gate+i] for i in (6,9,11,14,17,20,23,26,29)]==['ssl a2','movi.n a8, 0x1','sll a8, a8','memw','l32i a3, a3, 0x2e8','ssr a2','and a3, a3, a8','srl a2, a3','retw.n']
 mode=cb+100
 assert lit(mode+9)==active and ops[mode+14]=='addi a2, a2, 0x34'
 calls=[pc for pc,s in ops.items() if s==f'call8 0x{mode:08x}']
 print('mode calls',[(hex(pc),ops[pc+3]) for pc in calls])
 refs={}
 for pc,s in ops.items():
  if s.startswith('l32r '):
   v=word(int(s.split()[-1],16))
   if active<=v<stage:refs.setdefault(hex(v-active),[]).append(hex(pc))
 print('active interior',refs)
 assert len(calls)==2 and all(ops[k+3]=='l8ui a10, a10, 0xc' for k in calls)
 loop=int(ops[calls[1]-5].split()[-1],16)
 assert lit(loop+5)==active
 assert [ops[loop+i] for i in [3,11,14,19,28,34]]==['movi.n a3, 0x14','movi a4, 0x64','mull a4, a2, a4','add a2, a4, a5','l32i a8, a2, 0x48','addi.n a2, a2, 0x4']
 print('bulk reader',hex(loop),'20 words +48..+97')
