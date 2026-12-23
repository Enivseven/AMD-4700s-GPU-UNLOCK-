"""Thumb simulation with private synthetic pages. No hardware connections."""
from pathlib import Path
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_PC,UC_ARM_REG_SP
from struct import pack,unpack_from
import zlib,hashlib
seen=set()
for p in sorted(Path('extracted/psp').glob('*/ABL4~*')):
 raw=p.read_bytes()
 b=zlib.decompress(raw[256:])
 assert len(b)==unpack_from('<I',raw,0x50)[0]
 offsets=[b.find(pack('<I',a)) for a in (0x50200,0x1012015c,0x10120160)]
 print(p.parent.name,hashlib.sha256(b).hexdigest()[:12],*map(hex,offsets))
 if p.parent.name.startswith('4700s'):
  assert offsets==[-1]*3
  continue
 if b in seen:continue
 seen.add(b)
 loc=offsets[0]
 assert loc>0 and offsets[1]==loc+4
 # Locate Thumb LDR r1 pointing at the source literal and verify subsequent helper calls.
 refs=[i for i in range(loc-1024,loc,2) if b[i+1]==0x49 and ((i+4)&~3)+4*b[i]==loc]
 print('refs',list(map(hex,refs)))
 from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
 md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
 start=refs[0]
 calls=[x for x in md.disasm(b[start:start+80],start) if x.mnemonic=='bl'][:4]
 helpers=[int(x.op_str[1:],0) for x in calls]
 assert helpers[:2]==helpers[2:]
 print('helpers',list(map(hex,helpers)))
 for val in (0x12345678,0):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
  base=0x100000
  u.mem_map(base,0x50000)
  u.mem_write(base,b)
  u.reg_write(UC_ARM_REG_SP,base+0x30000)
  pages={0x50000:base+0x40000,0x10120000:base+0x41000}
  u.mem_write(pages[0x50000]+0x200,pack('<I',val))
  u.mem_write(pages[0x50000]+0x114,pack('<I',0xdead1234))
  for helper in helpers[:2]:
   for i in range(helper,helper+26,2):
    if b[i+1]==0x4e or b[i+1]==0x48:
     u.mem_write(base+((i+4)&~3)+4*b[i],pack('<I',base+0x35000))
  def hook(u,a,n,_):
   ins=next(md.disasm(bytes(u.mem_read(a,n)),a-base))
   if ins.mnemonic=='svc':
    if ins.op_str=='#4':u.reg_write(UC_ARM_REG_R0,pages[u.reg_read(UC_ARM_REG_R0)])
    else:assert ins.op_str=='#5'
   elif ins.mnemonic=='bl' and a-base<start:
    assert int(ins.op_str[1:],0)<0x3000
   else:return
   u.reg_write(UC_ARM_REG_PC,(a+n)|1)
  u.hook_add(UC_HOOK_CODE,hook)
  stop=base+calls[-1].address+4
  u.emu_start((base+start)|1,stop,count=500)
  assert u.reg_read(UC_ARM_REG_PC)==stop
  out=[int.from_bytes(u.mem_read(pages[0x10120000]+i,4),'little') for i in (0x15c,0x164)]
  print('synthetic outputs',list(map(hex,out)))
  assert out==[val,0xdead1234]
