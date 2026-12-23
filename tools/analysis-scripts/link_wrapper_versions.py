"""Find P5 link routine and wrapper in distinct uncompressed PSP type 8 bodies."""
from pathlib import Path
import hashlib,re,struct
ref=next(Path('extracted/smu/body').glob('*0x8_0.58.7.1*')).read_bytes()
ops=[(int(a,16),int(n),s) for a,n,s in (l.split('\t',2) for l in Path('logs/xtensa/bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])]
def pattern(a,end):
 buf=b''
 for pc,n,s in ops:
  if a<=pc<end:
   data=ref[pc:pc+n]
   if s.startswith('call8 '):buf+=b'...'
   elif s.startswith('l32r '):buf+=re.escape(data[:1])+b'..'
   else:buf+=re.escape(data)
 return re.compile(buf,re.S)
def callee(d,i):
 x=int.from_bytes(d[i:i+3],'little')
 assert x&63==37
 return (i&~3)+4+4*((x>>6)-(262144 if x>>23 else 0))
def calls(d,target):
 return [hex(i) for i in range(len(d)-2) if d[i]&63==37 and callee(d,i)==target]
seen=set()
for p in sorted(Path('extracted/psp').glob('*/SMU_OFFCHIP_FW~0x8*'))+list(Path('extracted/smu/body').glob('*0x8*body.bin')):
 d=p.read_bytes() if p.name.endswith('.body.bin') else p.read_bytes()[256:256+len(ref)]
 if d in seen:continue
 seen.add(d)
 print(p.name,len(d),hashlib.sha256(d).hexdigest()[:12])
 for a,end in [(0x200f8,0x2021a),(0x2021c,0x20262),(0x20139,0x20158),(0x20197,0x201be)]:
  hits=[m.start() for m in pattern(a,end).finditer(d)]
  print(hex(a),list(map(hex,hits)))
  if a==0x2021c:
   for h in hits:
    inner=callee(d,h+26)
    print('wrapper',hex(h),'calls',hex(inner),'inner callers',calls(d,inner),'wrapper callers',calls(d,h),'pointers',d.count(struct.pack('<I',h)))
def lit(d,i):
 assert d[i]&15==1
 return struct.unpack_from('<I',d,((i+3)&~3)+4*(int.from_bytes(d[i+1:i+3],'little')-65536))[0]
for p in sorted(Path('extracted/psp').glob('*/SMU_OFFCHIP_FW~0x8_0.4D.D.0')):
 d=p.read_bytes()[256:256+len(ref)]
 delta=0x27e58-0x200f8
 print(p,hashlib.sha256(d).hexdigest())
 count=0
 for a,n,s in ops:
  if not 0x200f8<=a<0x2021a:continue
  i=a+delta
  if s.startswith('l32r'):
   assert d[i]==ref[a] and lit(d,i)==lit(ref,a)
   count+=1
  elif s.startswith('call8'):print('helper',hex(callee(ref,a)),hex(callee(d,i)))
  elif a==0x20109:
   assert d[i:i+3]==bytes.fromhex('426a99') and ref[a:a+3]==bytes.fromhex('426a9d')
   print('destinations',hex(lit(ref,0x20101)+4*ref[a+2]),hex(lit(d,0x27e61)+4*d[i+2]))
  else:assert ref[a:a+n]==d[i:i+n]
 print('identical literal values',count,'call8 hits',calls(d,0x27e58),'pointers',d.count(struct.pack('<I',0x27e58)))
