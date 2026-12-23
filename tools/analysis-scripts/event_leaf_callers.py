"""Find decoded and undecoded direct calls, branch references and pointers to record helpers."""
from pathlib import Path
import struct,json,re
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in p.with_name(p.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 h,=[a-12 for a,(n,s) in ops.items() if s=='movi a6, 0x7bc']
 leaves={int(ops[h+i][1].split()[1],16) for i in [64,123,134,149,-56,-41]}
 assert len(leaves)==6
 shifts=[pc for pc,(_,s) in ops.items() if re.fullmatch("slli a[0-9]+, a2, 0xc",s) and 0x1bf00<=pc<0x1c400]
 leaves.update(max(i for i,(_,s) in ops.items() if i<pc and s.startswith("entry ")) for pc in shifts)
 assert len(leaves)==10
 for off in (-35,73,155):
  assert ops[h+off][1].startswith("bbci ") and ", 0x2," in ops[h+off][1]
 targets=leaves|{h-160,h}
 print(p.stem)
 for fn in sorted(targets):
  refs=[pc for pc,(n,s) in ops.items() if s.startswith(('call','j ','b')) and s.endswith(f'0x{fn:08x}')]
  ptr=[m.start() for m in re.finditer(re.escape(struct.pack('<I',fn)),d)]
  print(hex(fn),'decoded',*[hex(i) for i in refs],'pointers',*[hex(i) for i in ptr])
  if fn in leaves:assert all(h-160<=x<h+265 for x in refs)
 for pc in range(len(d)-2):
  if d[pc]&15!=5:continue
  imm=int.from_bytes(d[pc:pc+3],'little')>>6
  if imm>=1<<17:imm-=1<<18
  dst=(pc&~3)+4+4*imm
  if dst not in targets or ops.get(pc,(0,''))[1].startswith('call'):continue
  overlap=[hex(x) for x in range(pc-2,pc) if x in ops and x+ops[x][0]>pc]
  print('extra raw',hex(pc),'call',((d[pc]>>4)&3)*4,hex(dst),'overlap',overlap)
 # Resolve literal loads referencing any byte of each list, including interiors.
 for label,pat in [('one','120003'),('six','2300031000010b00030c0003290003280001'),('seven','0b00030c00032900032800011000010f0003230003')]:
  data=bytes.fromhex(pat)
  assert all(flag&4==0 for flag in data[2::3])
  if label=='one':
   addr=0x151d0 if p.name.startswith('bc') else 0x151b0
   assert d[addr:addr+3]==data
  else:
   addr=d.index(data)
  uses=[]
  for pc,(n,s) in ops.items():
   if not s.startswith('l32r '):continue
   at=int(s.split()[-1],16)
   if at+4>len(d):continue
   val=struct.unpack_from('<I',d,at)[0]
   if addr<=val<addr+len(data):uses.append((hex(pc),val-addr))
  print(label,hex(addr),uses)
 base=0x15200 if p.name.startswith('bc') else 0x151c0
 word=lambda off:struct.unpack_from('<I',d,off)[0]
 assert all(word(base+4*i)==word(base+4) for i in range(32,64))
 assert all(word(base+4*i) in ops for i in range(64))
 print('table extent',hex(base),hex(base+256),'last 32 slots same stub',hex(word(base+4)))
