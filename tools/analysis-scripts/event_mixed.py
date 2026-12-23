"""Model bank 2 dispatch with independent event mask and key samples."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def word(i):return struct.unpack_from('<I',d,i)[0]
 for pc,s in {0x1459:'l32i a3, a2, 0x208',0x1461:'l32i a2, a2, 0x208',0x1467:'and a13, a3, a13',0x147f:'extui a13, a3, 0x0, 0x10',0x1484:'l8ui a11, a10, 0x5',0x2703:'s16i a5, a7, 0x8',0x2709:'s32i.n a4, a7, 0x4',0x270b:'s32i.n a2, a7, 0x0',0x1443:'addi.n a3, a3, -0x1',0x1445:'and a3, a2, a3',0x144b:'bnez a3, 0x000013df'}.items():assert ops[pc]==s
 desc={}
 for i in range(67):
  a=word(0xbb8)+i*20
  if d[a:a+3]==bytes([108,0,62]) and d[a+4]==2 and d[a+6]:
   desc[1<<d[a+3]]=(i,d[a+5],hex(word(a+16)),d[a+9])
 assert sum(desc)==0x36
 print(p.stem,desc)
 for mask in range(1,64):
  if mask&~0x36:continue
  first=desc[mask&-mask][1]; order=[];m=mask
  while m:
   order.append(desc[m&-m][0]);m&=m-1
  print(hex(mask),first,order)
 if p.name.startswith(('bc','c03')):
  ver='58.7.1' if p.name.startswith('bc') else '46.D.0'
  peer={int(a,16):s for a,n,s in (l.split('\t') for l in Path('logs/xtensa/peer-'+ver+'.instructions.tsv').read_text().splitlines()[1:])}
  pc=int(desc[2][2],16)
  def t(i):return int(peer[i].split()[-1],16)
  assert peer[t(pc+19)+3]=='retw.n'
  loop=t(pc+41)
  assert peer[loop+47]=='callx8 a8'
  for i in range(8):
   src=word(word(t(loop+17))+4*i)
   dest=(src&word(t(loop+6)))+word(t(loop+9))+512
   fn=word(word(t(loop+33))+4*i)
   print('peer',i,hex(src),hex(dest),hex(fn),d[fn:fn+5].hex())
