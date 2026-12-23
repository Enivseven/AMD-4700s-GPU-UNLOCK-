"""Cross-check both invalidation loops in the archived Xtensa images."""
import csv,json,re,struct
from pathlib import Path
src=Path('sources')
with open('logs/live-bc250-2026-11-27/ip-discovery-sysfs.tsv') as f:
 bases={int(r['hw_id']):int(r['bases'].split(',')[0],16) for r in csv.DictReader(f,delimiter='\t') if r['instance']=='0' and r['hw_id'] in ('11','34')}
for id,prefix,h,base,disp in [(11,'GC','gc_10_1_0',0x110a200,0x8c),(34,'MM','mmhub_2_0_0',0x1169a00,0x18c)]:
 defs=(src/(h+'_offset-6.19.10.h')).read_text()
 for field,off in [('REQ',disp),('ACK',disp+0x48),('ADDR_RANGE_LO32',disp+0x90),('ADDR_RANGE_HI32',disp+0x94)]:
  key='mm'+prefix+'VM_INVALIDATE_ENG0_'+field
  idx=int(re.search(r'#define '+key+r'\s+(0x\w+)',defs)[1],16)
  assert 0x1100000+4*(bases[id]+idx)==base+off
  print(key,hex(base+off))
ref=None
for p in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(p.read_text())['file']).read_bytes()
 ops={int(a,16):(int(n),s) for a,n,s in (l.split('\t',2) for l in p.with_name(p.name.replace('-queues.json','-body.instructions.tsv')).read_text().splitlines()[1:])}
 v,=[i-22 for i,(_,s) in ops.items() if s=='s32i a8, a5, 0x11c' and ops.get(i+6,(0,''))[1]=='s32i a9, a5, 0x120']
 body=[];lits=[]
 pc=v
 while pc<v+126:
  n,op=ops[pc]
  if op.startswith('l32r'):
   a=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
   lits.append(struct.unpack_from('<I',d,a)[0]);body.append((d[pc],lits[-1]))
  else:body.append(d[pc:pc+n])
  pc+=n
 assert lits==[0xfff8ffff,0xf80000,0xffff,0x110a200,0x1169a00]
 if ref is None:ref=body
 assert ref==body and op=='retw.n'
 for pos,reg in [(67,11),(121,15)]:
  b=d[v+pos:v+pos+3]
  assert b==bytes([0x47,0x10+reg,0xf1]) and 4+int.from_bytes(b[2:],'little',signed=True)==-11
 print(p.name,hex(v),len(body),'same normalized sequence')
for gc,mm in [(0,0),(0xffffffff,0),(0,0xffffffff),(0xfffe,0xfffe),(0x1ffff,0)]:
 print(hex(gc),hex(mm),'GC repeats' if gc&65535==65535 else 'MM repeats' if mm&65535==65535 else 'returns')
