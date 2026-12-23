"""Cross-check raw Xtensa CALL8 encodings and the previously unlisted parent helper."""
from pathlib import Path
import struct,json,hashlib
p=Path('logs/xtensa')
def word(d,i):return struct.unpack_from('<I',d,i)[0]
def lit(d,i):return word(d,((i+3)&~3)+4*(((word(d,i)>>8)&65535)-65536))
def calls(d,h):
 return {i for i,c in enumerate(d[:-3]) if c&63==37 and ((i&~3)+4+4*((word(d,i)>>6)&262143))%1048576==h}
def listing(f):
 return {int(a,16):(int(n),s) for a,n,s in (l.split('\t') for l in f.read_text().splitlines()[1:])}
r=Path('extracted/smu/comparison/robin3.body.bin').read_bytes()
ops=listing(p/'robin3-init.instructions.tsv')
assert 0x1b0ae in calls(r,0x234a0) and ops[0x23536][1]=='retw.n'
assert lit(r,0x23521)+0x35c==0x115f95c and lit(r,0x23524)==0x4c000
print('Robin3 init 234a0 OR 4c000 at 115f95c then return 23536')
data=[('robin3',r,ops,0x233e8)]
for q in sorted(p.glob('*-queues.json')):
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 listing0=listing(q.with_name(q.stem.replace('-queues','-body.instructions.tsv')))
 h=next(a for a in listing0 if listing0[a][1]=='entry a1, 0x20' and listing0.get(a+3,(0,''))[1]=='movi.n a10, 0x4' and len([1 for n,s in listing0.values() if s==f'call8 0x{a:08x}']) in (26,30))
 data.append((q.stem,d,listing0,h))
for name,d,rows,h in data:
 raw=calls(d,h)
 listed={a for a,(n,s) in rows.items() if s==f'call8 0x{h:08x}'}
 assert listed<=raw
 start=0x242a0 if d==r else min(raw-listed)-41
 root=lit(d,start+3)
 assert root+0x254==d.index(bytes.fromhex('14b10500'))
 found=set()
 for a,(n,s) in ops.items():
  if not 0x242a0<=a<0x24330:continue
  j=a-0x242a0+start
  if s.startswith('call8 '):found.add(j);assert j in raw
  elif s.startswith('l32r '):assert d[j]==r[a]
  else:assert d[j:j+n]==r[a:a+n],(name,hex(j))
 assert raw==listed|found
 targets={word(d,root+72*i+8)+word(d,root+72*i+k) for i in range(8) for k in (40,32,36,48,44,28)}
 assert not targets.intersection([0x5b1a8,0x5b1d0,0x5b1f8,0x5b220])
 print(name,hex(h),'raw',len(raw),'listed',len(listed),'parent helper',hex(start),'addresses',len(targets))
for ver in ('6.0','7.1'):
 files=list(Path('extracted/psp').glob('*/SMU_OFFCHIP_FW*58.'+ver))
 bodies={f.read_bytes()[256:-256] for f in files}
 b,=bodies
 print(ver,len(files),hashlib.sha256(b).hexdigest(),[b.count(struct.pack('<I',v)) for v in (0x5b1a8,0x5b1d0,0x5b1f8,0x5b220)])
