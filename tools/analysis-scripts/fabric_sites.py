"""Identify exclusion witnesses in straight-line UEFI argument setup."""
from pathlib import Path
import re,struct,subprocess,collections
summary=collections.Counter()
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdFabricAri*/*image section/body.bin')):
 d=p.read_bytes()
 pei=d[:2]==b'VZ'
 sig='558bec837d08025356578bd88bf1' if pei else '48895c240848896c241048897c241841544883ec20498bd9'
 entry=d.index(bytes.fromhex(sig))
 if pei:
  start=struct.unpack_from('<I',d,52)[0]+40-struct.unpack_from('<H',d,6)[0]
  size=struct.unpack_from('<I',d,48)[0]
  args=['-D','-b','binary','-mi386',f'--start-address={start}',f'--stop-address={start+size}']
 else:
  h=struct.unpack_from('<I',d,60)[0]
  sec=h+24+struct.unpack_from('<H',d,h+20)[0]
  size,start=struct.unpack_from('<II',d,sec+8)
  args=['-d']
 out=subprocess.check_output(['objdump',*args,'-Mintel','--no-show-raw-insn',str(p)],stderr=subprocess.DEVNULL,text=True)
 ops=[(int(a,16),' '.join(s.split())) for a,s in re.findall(r'^\s*([0-9a-f]+):\s+([^\n]+)',out,re.M)]
 targets={int(m[1],16) for _,s in ops if (m:=re.match(r'j\w+ 0x([\da-f]+)',s))}
 raw={i for i in range(start,start+size-4) if d[i] in (232,233) and i+5+struct.unpack_from('<i',d,i+1)[0]==entry}
 print(p.parts[2],p.parts[-3],len(raw))
 for i,(pc,op) in enumerate(ops):
  if pc not in raw:continue
  raw.remove(pc)
  buf=[]
  for a,s in reversed(ops[max(0,i-26):i]):
   if s.startswith(('j','ret')):break
   buf.insert(0,s)
   if a in targets:break
  vals={};stack=[]
  def reg(x):return {'r8d':'r8','r9d':'r9','esi':'rsi','ebx':'rbx'}.get(x,x)
  def get(x):return int(x,16) if x.startswith('0x') else vals.get(reg(x))
  for s in buf:
   code,_,arg=s.partition(' ')
   dst,*src=arg.split(',')
   k=reg(dst)
   if code=='call':
    vals={k:v for k,v in vals.items() if k in ('rsi','rbx')};stack=[]
   elif code=='push':stack.append(get(dst))
   elif code=='pop':vals[k]=stack.pop() if stack else None
   elif code=='mov' and src:vals[k]=get(src[0])
   elif code=='xor' and src==[dst]:vals[k]=0
   elif code=='inc' and vals.get(k)!=None:vals[k]+=1
   elif code not in ('cmp','test'):vals[k]=None
  f,r=(vals.get(k) for k in (('ecx','eax') if pei else ('r8','r9')))
  excluded=f not in (None,1) or r not in (None,0xd0)
  summary[pei,excluded]+=1
  print(hex(pc),f,r,'excluded' if excluded else 'REVIEW '+';'.join(buf))
 assert not raw,raw
print(summary)
