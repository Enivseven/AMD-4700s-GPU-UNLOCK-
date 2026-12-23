"""Offline RMW comparison against C03 samples. No hardware access."""
from pathlib import Path
import struct,json,re
p=Path('logs/xtensa')
rows=[json.loads(l) for l in Path('logs/ssd-evidence/combined-c03-gate-run.jsonl').read_text().splitlines()]
keys=(0x5a320,0x5a32c,0x5a330,0x5a334)
obs={r['event']:tuple(int(r['values'][hex(k)],16) for k in keys) for r in rows if 'values' in r}
def save(x):
 a,b,c,d=x
 return a|2,(b&~23)|8,(c&~1)|14,d&~48
def prep(x):
 a,b,c,d=x
 return a&~2,(b|23)&~8,(c|1)&~14,d|48
b,t=obs['baseline'],obs['prepared']
assert save(t)==save(b)==b and prep(t)==prep(b)==t and t!=b
assert t==obs['combined']==obs['restored']
print('save(prepared)=baseline',b,'prep(baseline)=prepared',t,'bit changes',sum((i^j).bit_count() for i,j in zip(b,t)))
ref=None
for q in sorted(p.glob('*-queues.json'),key=lambda f:not f.name.startswith('c03')):
 name=q.name.split('-')[0]
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 sites=[int(l.split()[4],16) for l in (p/'smuio-prep-window.txt').read_text().splitlines() if l.startswith(name+' 0x115a32c s32i ')]
 s,r=sites
 assert ops[s-0x56]=='movi.n a12, 0xfe' and ops[s-0x2e]=='movi.n a10, 0x2'
 def replay(pc,end,initial):
  regs={'a12':0xfffffffe,'a10':2} if pc==s else {}
  if pc==r and ops.get(pc-2)=="movi.n a6, 0x1":regs["a6"]=1
  mem=dict(zip(keys,initial))
  written=[]
  for k,v in ops.items():
   if not pc<=k<=end:continue
   op,_,arg=v.partition(' ')
   dst,*src=arg.split(', ')
   if op=='l32r':regs[dst]=struct.unpack_from('<I',d,int(src[0],0))[0]
   elif op in ('movi.n','movi'):
    x=int(src[0],0)
    regs[dst]=(x-256 if op=='movi.n' and x>=224 else x)&0xffffffff
   elif op in ('l32i','s32i'):
    addr=regs[src[0]]+int(src[1],0)-0x1100000
    if op=='l32i':regs[dst]=mem[addr]
    else:
     mem[addr]=regs[dst]
     written.append(addr)
   elif op=='and':regs[dst]=regs[src[0]]&regs[src[1]]
   elif op=='or':regs[dst]=regs[src[0]]|regs[src[1]]
   elif op=='call8':regs={a:x for a,x in regs.items() if int(a[1:])<8}
   else:assert op=='memw',v
   if len(written)==4:break
  assert set(written)==set(keys)
  return tuple(mem.values())
 for initial in (b,t,(0,)*4,(0xffffffff,)*4):
  assert replay(s,s+0x60,initial)==save(initial)
  assert replay(r,r+0x60,initial)==prep(initial)
 print(name,hex(s),hex(r),'both transformations verified')
