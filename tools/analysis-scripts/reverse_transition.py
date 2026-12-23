"""Check signed MOVI.N masks and reverse-transition register accesses."""
from pathlib import Path
import struct,json
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 from startup_flow import accesses
 pairs={int(a,16):(int(n),s) for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def imm(pc):
  a,b=d[pc:pc+2]
  assert a&0x8f==12 and ops[pc].startswith(f'movi.n a{b&15}, ')
  v=((a>>4)<<4)|(b>>4)
  if v>=96:v-=128
  assert int(ops[pc].split()[-1],0)&255==v&255
  return v
 print(p.name)
 for pc,s in ops.items():
  if s.startswith('movi.n '):imm(pc)
 hits=accesses(set(pairs),pairs,d,{},wide=True)
 def entry(pc):return max(i for i,s in ops.items() if i<=pc and s.startswith('entry '))
 k,=[pc for pc,a,s in hits if a==0x115abf0 and s=='s32i a9, a5, 0x1f0']
 assert imm(k-17)==-1 and ops[k-15]=='xor a10, a2, a10' and ops[k-6]=='and a9, a9, a10'
 print('bit1 mask',hex((imm(k-17)^2)&0xffffffff))
 for pc,a,s in hits:
  if a in (0x1d80c14,0x1d80814,0x100b034) and s.startswith('s'):
   print(hex(entry(pc)),hex(pc),hex(a),ops[pc-6],[(hex(t),imm(t)) for t in range(pc-20,pc) if ops.get(t,'').startswith('movi.n ')])
 stores=[pc for pc,a,s in hits if a==0x100b034 and s.startswith('s')]
 a,b=stores[-2:]
 assert imm(a-29)==4 and b-a==36
 assert ops[a-6]=='or a10, a10, a8' and ops[b-9]=='or a5, a5, a8'
 if p.name.startswith('bc'):
  assert stores[0]==0x2a324 and len(stores)==3
  assert imm(0x2a2f7)==1 and ops[0x2a31e]=='or a2, a2, a4'
 else:assert len(stores)==2
 assert imm(0x1138)==-1 and ops[0x10f8]=='extui a12, a2, 0x0, 0x8'
 print('checked MOVI.N',sum(s.startswith('movi.n ') for s in ops.values()),'no directly identified b034 clear')
