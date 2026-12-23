"""Offline restricted replay through first GCEA credit write, no device access."""
from pathlib import Path
import subprocess,sys,json
def table(n):
 rows=subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',str(n)],text=True)
 return {int(a,16):bytes.fromhex(raw) for a,op,arg,raw,edges in (l.split() for l in rows.splitlines())}
t=table(22)
six=table(6)
assert six[0xa58d][0:3]==bytes.fromhex('422100')
cases=six[0xa58d][3:-2]
targets={cases[i+1]:0xa584+int.from_bytes(cases[i+2:i+4],'little') for i in range(0,len(cases),4)}
assert six[targets[1]]==bytes.fromhex('020000e30d')
prefix={a:v for a,v in t.items() if a<=0xa7e6}
for f in Path('extracted/atom-embedded').glob('*.rom'):
 d=f.read_bytes()
 assert d[0xa67b]==0 and all(d[a:a+len(v)]==v for a,v in {**prefix,**six}.items())
print('ROM copies',len(list(Path('extracted/atom-embedded').glob('*.rom'))),'selector destinations',targets)
obs=next(e['values'] for e in map(json.loads,Path('logs/ssd-evidence/combined-c03-gate-run.jsonl').read_text().splitlines()) if e['event']=='combined')
assert int(obs['0xa600'],16)==0xffffffff
def replay(size,base,blocked):
 mask=0xffffffff
 regs={};ws={};hub={0x1a857:base};ps=None;idx=None
 reads=[]
 for pc,b in prefix.items():
  op=b[0]
  if b==bytes.fromhex('370000'):continue
  if b==bytes.fromhex('5206'):
   assert ps==1
   ps=size
   continue
  attr=b[1]
  assert attr in (0,1,2,5,13)
  dest=int.from_bytes(b[2:4],'little') if op==1 else b[2]
  val=int.from_bytes(b[4 if op==1 else 3:],'little')
  if attr==0:
   if val==1:val=hub.get(idx,0)
   else:
    reads.append((pc,val))
    val=mask if blocked else regs[val]
  elif attr==1:val=ps
  elif attr==2:val=ws[val]
  if op==1:
   if dest==0:idx=val
   elif dest==1:hub[idx]=val
   else:regs[dest]=val
  elif op==2:ps=val
  elif op==3:ws[dest]=val
  elif op==0x1a:ps>>=val
  elif op==0x2c:ps=(ps+val)&mask
  elif op==0x14:ps=(ps<<val)&mask
  elif op==0x0e:ps|=val
  elif op==0x33:ws[dest]=(ws[dest]-val)&mask
  elif op==0x2d:ws[dest]=(ws[dest]+val)&mask
  else:raise ValueError(hex(pc))
 assert reads==[(0xa7be,0x2981),(0xa7c3,0x2980)]
 assert regs[0x2afa]==0x3f3f3f4f
 assert hub[0x1a862]==regs[0x2976]
 assert regs[0x2976]==base+(0 if blocked else (size>>4)-1)
 print(size,'GC reads',('all ones' if blocked else 'echo writes'),'requested start/end',hex(regs[0x2975]),hex(regs[0x2976]),'hub end',hex(hub[0x1a862]))
for size in [256,512]:
 for blocked in (False,True):replay(size,0x460,blocked)

for device,row in json.loads(Path('logs/ssd-evidence/paired-mmhub-gfxhub-fb-readonly.json').read_text()).items():
 size,offset,mm_base,mm_top,gc_offset,gc_base,gc_top=[int(row[k],16) for k in ('0x378c','0x6a15c','0x6a1b0','0x6a1b4','0xa5ac','0xa600','0xa604')]
 blocked=gc_base==gc_top==0xffffffff
 assert blocked or (gc_base,gc_top,gc_offset)==(0xf400,0xf400+size//16-1,offset)
 print(device,'archived inputs, hypothetical unchanged readback')
 replay(size,offset,blocked)
 print('expected end',hex(offset+size//16-1),'MM FB pair',hex(mm_base),hex(mm_top))
