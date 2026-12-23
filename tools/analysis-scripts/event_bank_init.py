"""Static descriptor initialization and direct clear call audit."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def target(i):return int(ops[i].split()[-1],16)
 def lit(i):return struct.unpack_from('<I',d,target(i))[0]
 assert d[0xe0c:0xe0f]==bytes.fromhex('e53a00')
 assert ops[0x11d3]=='s32i.n a3, a1, 0x8' and ops[0x1296]=='addx4 a13, a12, a1'
 assert ops[0x128e].startswith('beqz a11,') and ops[0x1291].startswith('beqz.n a8,')
 assert [target(k) for k in (0x12a7,0x12b6,0x12d0)]==[0x1590,0x1614,0x1698]
 assert ops[0x12ca]=='sll a13, a13' and ops[0x16ce]=='or a10, a10, a5'
 assert lit(0x1489)==0x13d0
 print(p.stem,'bank 2 input',hex(lit(0x1453)+0x208))
 mask=0
 for i in range(target(0x127b)):
  pos=lit(0x1278)+20*i
  page,sub,bit,bank,worker,en,valid,val=struct.unpack_from('<H7B',d,pos)
  if page!=108 or bank!=2 or not (en and valid):continue
  addr=lambda pc,base:((lit(pc)+page*4096+bank*4)&lit(0x1272))+base
  route=(lit(0x11cb)&lit(0x1272))|lit(0x1275)
  mask|=1<<bit
  print(i,sub,worker,hex(addr(0x15ab,lit(0x15b8))),hex(route),hex(addr(0x162f,lit(0x163c))),val,hex(addr(0x16b3,lit(0x16c0)+512)),hex(1<<bit))
 assert mask==0x36
 print('post-loop',hex((lit(0x1576)+108*4096 & lit(0x1573))+lit(0x1581)),hex(lit(0x12de)))
 for pc,s in ops.items():
  if s!='call8 0x0000173c':continue
  owner=max(k for k in ops if k<pc and ops[k].startswith('entry '))
  print('clear',hex(pc),hex(owner),[hex(k) for k,v in ops.items() if v==f'call8 0x{owner:08x}'],ops.get(pc-8))
