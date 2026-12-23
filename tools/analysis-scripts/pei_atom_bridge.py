"""Replay PEI memory routing into ATOM. Only synthetic inputs, no device access."""
from pathlib import Path
import re,struct
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EAX as AX,UC_X86_REG_ESP as SP,UC_X86_REG_EDX as DX,UC_X86_REG_ECX as CX,UC_X86_REG_EIP as IP
def simulate(p,inputs):
 d=p.read_bytes()
 start=d.index(bytes.fromhex('b91a0001c00f32'))
 end=d.index(bytes.fromhex('6a006af968e0330000'),start)
 def target(i):
  assert d[i]==232
  return i+5+int.from_bytes(d[i+1:i+5],'little',signed=True)
 wr=target(d.index(bytes.fromhex('6840a10600'),start)+5)
 rd=target(d.index(bytes.fromhex('685c00b113'),start)+9)
 dbg=target(d.index(bytes.fromhex('53 6a00 e8'),start)+3)
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(0x10000,0x50000)
 u.mem_write(0x10000,d)
 u.reg_write(SP,0x30000)
 regs=dict(inputs)
 def word(a):return int.from_bytes(u.mem_read(a,4),'little')
 def step(u,a,n,_):
  i=a-0x10000
  if d[i:i+2]==b'\x0f\x32':
   x=regs[u.reg_read(CX)]
   u.reg_write(AX,x&0xffffffff)
   u.reg_write(DX,x>>32)
  elif d[i]==232:
   t=target(i)
   sp=u.reg_read(SP)
   k,ptr=word(sp),word(sp+4)
   if t==rd:u.mem_write(ptr,struct.pack('<I',regs.get(k,0)))
   elif t==wr:regs[k]=word(ptr)
   elif t!=dbg:
    assert d[t:t+3]==bytes.fromhex('558bec')
    return
  else:return
  u.reg_write(IP,a+n)
 u.hook_add(UC_HOOK_CODE,step)
 u.emu_start(0x10000+start,0x10000+end,count=400)
 assert u.reg_read(IP)==0x10000+end
 return [regs[k] for k in range(0x6a140,0x6a15c,4)]
inputs={0x13b1005c:1,0x13b10060:2,0x13b0004c:4,0x13b00084:8,0xc001001a:0xc0000000,0xc001001d:0x470000000}
for p in sorted(Path('disassembly').glob('*/AmdNbioGfxARIPei-*.0.bin')):
 v=simulate(p,inputs)
 print(p.parent.name,*map(hex,v))
 assert v==[1,2,4,8,0xc0000000,0x70000001,4]
 masks=[0,0,0xff7fffff,0xfffffff7,0x7ffffe,0x7ffffe,0xfffff000]
 old={0x6a140+4*i:0xffffffff for i in range(7)}
 assert simulate(p,{**dict.fromkeys(inputs,0),**old})==[m|(i==5) for i,m in enumerate(masks)]
import subprocess,sys
cfg={int(line.split()[0],16):bytes.fromhex(line.split()[3]) for line in subprocess.check_output([sys.executable,'scripts/atom16_cfg.py','22'],text=True).splitlines()}
h=Path('sources/gc_10_1_0_offset.h').read_text()
for i in range(8):
 pc=0xa737+i*14
 sel,mov=cfg[pc],cfg[pc+8]
 assert sel[:4]==bytes.fromhex('01050000') and mov[:2]==bytes.fromhex('0100') and mov[4:]==bytes.fromhex('0100')
 src=4*int.from_bytes(sel[4:],'little')
 dst=4*int.from_bytes(mov[2:4],'little')
 assert src==0x6a140+4*i and dst==0xa590+4*i
 name=re.findall(r'#define (mmGCMC_\w+)\s+0x%x\b'%(dst//4-0x1260),h)
 print(hex(pc),hex(src),'->',hex(dst),name,'prior mask',hex((masks+[0])[i]))
 assert len(name)==1 and re.search(r'#define '+name[0]+r'_BASE_IDX\s+0\b',h)
assert re.search(r'#define GC_BASE__INST0_SEG0\s+0x00001260',Path('sources/navi10_ip_offset-v6.12.h').read_text())
