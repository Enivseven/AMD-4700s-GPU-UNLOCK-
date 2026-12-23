"""Branch replay of P5 200f8 and 2021c. Synthetic status, no hardware."""
from credit_replay import op,word
from itertools import product
def simulate(arg,status):
 r={'a2':0x1234};m={0x1109dec:0xffffffff,0x110abe8:0x3f3f3f4f}
 writes=[];calls=[];pc=0x2021f;ret=None
 for _ in range(220):
  s=op[pc];nxt=pc+int(sizes[pc])
  ins,_,args=s.partition(' ')
  t,*args=args.split(', ')
  a,b,c=([r[x] if x.startswith('a') else int(x,0) for x in args]+[0]*3)[:3]
  if ins=='call8':
   target=int(t,0);calls.append(target)
   if target==0xffc:r['a10']=arg
   elif target==0x200f8:
    ret=(nxt,r);r={};nxt=target+3
   elif target==0xfa8:return r['a11'],writes,calls
  elif ins=='retw.n':
   v=r['a2'];nxt,r=ret;r['a10']=v
  elif ins=='j':nxt=int(t,0)
  elif ins=='bnei':
   if r[t]!=a:nxt=b
  elif ins in ('beqz.n','bnez.n'):
   if (r[t]==0)==(ins=='beqz.n'):nxt=a
  elif ins=='s32i':
   writes.append((a+b,r[t]));m[a+b]=r[t]
  elif ins!='memw':
   if ins=='l32r':v=word(a)
   elif ins=='l32i':v=status[pc] if a+b==0x1108008 else m.get(a+b,0)
   elif ins=='movnez':v=a if b else r[t]
   elif ins=='movi.n':v=a-256 if a==254 else a
   elif ins in ('mov.n','movi'):v=a
   elif ins=='and':v=a&b
   elif ins=='or':v=a|b
   elif ins=='slli':v=a<<b
   elif ins=='extui':v=(a>>b)&((1<<c)-1)
   else:raise ValueError(s)
   r[t]=v&0xffffffff
  pc=nxt
 raise AssertionError
from pathlib import Path
sizes={int(a,16):n for a,n,s in (l.split('\t') for l in Path('logs/xtensa/bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
for arg in (0,1,2,3):
 for x,y,z in product((0,1),repeat=3):
  reply,w,calls=simulate(arg,{0x20139:x<<20,0x2015b:y<<16,0x20182:z<<20})
  if arg!=2:
   assert reply==1 and not w and calls==[0xffc,0xfa8]
   continue
  assert reply==(255 if z else 1)
  assert [v for k,v in w if k==0x100b008]==[0,1]
  assert dict(w)[0x1109dd8]==0x83f3f3f
  assert calls[-4:]==[0x1ff40,0x2004c,0x20078,0xfa8]
  print(x,y if x else '-',z,'mode',dict(w)[0x1109c08]>>15,'status reply',hex(reply),'writes',len(w))
print('32 cases checked. External calls assumed to return, preserving caller locals.')
