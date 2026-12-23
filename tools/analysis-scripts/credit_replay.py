"""Small arithmetic replay for three straight-line P5 fragments, no device access."""
from pathlib import Path
import struct
d=next(Path('extracted/smu/body').glob('*0x8_0.58.7.1*')).read_bytes()
op={int(a,16):s for a,n,s in (l.split('\t') for l in Path('logs/xtensa/bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
word=lambda a:struct.unpack_from('<I',d,a)[0]
ctx=word(0x171dc);g=word(0x17550);misc=g+0x3d8;stack=0x500000
def run(lo,hi,r,m):
 for pc,s in op.items():
  if not lo<=pc<=hi or s=='memw':continue
  ins,tail=s.split(' ',1)
  t,*args=tail.split(', ')
  a,b,c=([r[x] if x.startswith('a') else int(x,0) for x in args]+[0]*3)[:3]
  if ins=='s32i':m[a+b]=r[t];continue
  if ins=='l32r':v=word(a)
  elif ins=='l32i':v=m[a+b]
  elif ins=='l8ui':v=m[(a+b)&~3]>>(8*((a+b)&3))&255
  elif ins=='and':v=a&b
  elif ins=='or':v=a|b
  elif ins=='extui':v=(a>>b)&((1<<c)-1)
  elif ins in ('addi','addi.n','addmi'):v=a+b
  elif ins=='slli':v=a<<b
  elif ins=='srli':v=a>>b
  elif ins=='movi':v=a
  else:raise ValueError(s)
  r[t]=v&0xffffffff
def replay(source,saved,fabric,old):
 m={misc:old}
 run(0x201a6,0x20215,dict(a3=g,a15=source),m)
 link=m[misc]
 m={misc:saved}
 run(0x2a6c4,0x2a6ea,dict(a3=0,a4=ctx,a6=g,a7=word(0x1756c),a8=word(0x17574)),m)
 m.update({misc:old,stack:fabric,g+0x3cc:0,g+0x3d4:0})
 run(0x2a37b,0x2a432,dict(a1=stack,a5=ctx,a7=g,a13=0xffffff00),m)
 return link,m[misc],m[g+0x3cc],m[g+0x3d4]
base=replay(0,0,0,0)
for k,name in enumerate(('source','saved','fabric','old')):
 changes=[0]*4
 for bit in range(32):
  args=[0]*4;args[k]=1<<bit
  for i,val in enumerate(replay(*args)): changes[i]|=val^base[i]
 print(name,'effect masks (link misc, restore misc, restore cmd, restore data)',*map(hex,changes))
for args in [(0x3f3f3f4f,0,0,0),(0x3f3f3f4f,0x3f3f3f,0x100000,0),(0x101bf,0,0,0),(0,0xffffffff,0xffffffff,0)]:
 print(*map(hex,args),'->',*map(hex,replay(*args)))
assert replay(0x3f3f3f4f,0x3f3f3f,0x100000,0)[:2]==(0x83f3f3f,)*2
rom=next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()
assert struct.unpack_from('<BBHI',rom,0xa7e6)==(1,5,0xabe8//4,0x3f3f3f4f)
assert not any(d[ctx+0x110:ctx+0x1d0])
assert op[0x2a35e]=='call8 0x0001ee3c' and op[0x2a361]=='s32i.n a10, a1, 0x0'
print('verified Robin5 immediate and 48 zero initial context words')
