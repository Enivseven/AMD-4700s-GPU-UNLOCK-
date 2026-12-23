"""Offline IA32 fragment replay. External services stubbed, register arguments recorded only."""
from pathlib import Path
import struct,json
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX as AX,UC_X86_REG_ESP as SP,UC_X86_REG_EDI as DI,UC_X86_REG_EIP as IP
def run(code,start,end,base,size,enabled):
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x10000,0x50000)
 u.mem_write(0x10000,code)
 u.reg_write(SP,0x30000)
 u.reg_write(DI,0x40008)
 u.mem_write(0x40000,struct.pack('<QQI',base,size,2))
 u.mem_write(0x30028,struct.pack('<I',0x40100)) # zero count ends after this entry
 out={}
 def word(a):return int.from_bytes(u.mem_read(a,4),'little')
 def step(u,a,n,_):
  b=bytes(u.mem_read(a,n))
  if b[0]!=0xe8 and b[:2]!=b'\xff\x50':return
  sp=u.reg_read(SP)
  if b==bytes.fromhex('ff5004'):
   tokens.add(("get",hex(word(sp))))
   u.reg_write(AX,enabled)
  elif b==bytes.fromhex('ff5048'):
   tokens.add(("set",hex(word(sp))))
  elif word(sp) in (0x378c,0x6a15c,0x6a1b4):
   out[word(sp)]=word(word(sp+4))
  u.reg_write(IP,a+n)
 u.hook_add(UC_HOOK_CODE,step)
 u.emu_start(0x10000+start,0x10000+end,count=250)
 assert u.reg_read(IP)==0x10000+end
 return tuple(out[k] for k in (0x378c,0x6a15c,0x6a1b4))
rows=json.loads(Path('logs/ssd-evidence/paired-mmhub-gfxhub-fb-readonly.json').read_text())
maps=Path("logs/ssd-evidence/uma512-experiment-result-and-restore-2026-12-06.md").read_text()
import re
ranges=sorted(set((int(lo,16),int(hi,16)) for lo,hi in re.findall(r"`(0x[0-9a-f]+)–(0x46fffffff)`",maps)))
assert len(ranges)==2
for p in sorted(Path('disassembly').glob('*/AmdNbioGfxARIPei-*.0.bin')):
 code=p.read_bytes()
 start=code.find(bytes.fromhex('837f0802'))
 end=code.find(bytes.fromhex('68b4a10600'),start)+10
 if start<0 or end<10:
  print('unmatched',p.parent.name);continue
 tokens=set();results=[]
 for lo,hi in reversed(ranges):
  size=(hi-lo+1)>>20
  offset=lo>>24
  result=run(code,start,end,lo,hi-lo+1,1)
  row=rows["0x13fd" if size==256 else "0x13fe"]
  assert result[:2]==tuple(int(row[k],16) for k in ("0x378c","0x6a15c"))
  if size==256:assert result[2]==int(row["0x6a1b4"],16)
  assert result==(size,offset,offset+size//16-1)
  results.append('/'.join(map(hex,result)))
  assert run(code,start,end,offset<<24,size<<20,0)==(0,0,0xffffffff)
 assert run(code,start,end,0x400000000,2<<30,1)==(2032,0x400,0x47e)
 print(p.parent.name,hex(start),*results,sorted(tokens))
