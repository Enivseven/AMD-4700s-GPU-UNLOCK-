"""Offline constant-response cases for three specific group 7 polls."""
from pathlib import Path
import struct,json
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 def lit(i):return word(int(ops[i].split()[-1],16))
 g,=[i-8 for i,s in ops.items() if s=='addx8 a7, a2, a2' and ops.get(i+6)=='l8ui a8, a7, 0x14']
 t=min(i for i,s in ops.items() if s==f'call8 0x{g:08x}')-38
 base=lit(g+3)
 group=base+7*72
 selector=base+0x240+25*28
 assert lit(t+3)+128+25*28==selector and d[selector]==7 and lit(t+17)==base
 assert ops[t+34]==f'bnez.n a8, 0x{t+41:08x}' and ops[t+36]=='movi.n a11, 0x1'
 assert ops[g+23]==f'beq a8, a3, 0x{g+108:08x}'
 assert ops[g+103]=='s8i a6, a7, 0x14'
 assert ops[t+169]=='addi a9, a5, 0x24'
 def mapped(x):return (x&lit(g+17))+lit(g+20)+512
 x=word(group+8)
 addrs=[mapped(x+word(group+k)) for k in (52,60)]+[mapped(word(selector+20)+36)]
 assert addrs==[0x115f964,0x115f958,0x115f920]
 for pc,inst,bit in [(g+78,'bbci',8),(g+100,'bbsi',16),(t+183,'bbci',16)]:
  assert ops[pc].startswith(inst+' ') and ops[pc].endswith(f', {bit:#x}, 0x{pc-6:08x}')
 print(q.stem,hex(t),hex(g),'stored flag',d[group+20],'group write operand',hex(lit(g+83)))
 for flag in [0,1]:
  for val in [0,0xffffffff]:
   waits=[8,16,16];expect=[1,0,1]
   stop=next((hex(addrs[i]) for i in range(2 if flag else 0,3) if val>>waits[i]&1!=expect[i]),'passes selected polls')
   print('flag',flag,'constant',hex(val),stop)
 end,=[i for i,s in ops.items() if s=='s32i a14, a2, 0x374' and ops.get(i-8)=='s32i a15, a2, 0x358']
 assert lit(end-14)==lit(g+83)==0x10000
 assert ops[end-17].startswith('bbci a13, 0x8,') and ops[end+3]=='retw.n'
