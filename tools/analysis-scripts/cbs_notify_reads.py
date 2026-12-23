"""Offline Robin5 notify tail, intercept setters and optional action dispatch."""
from p5_setup_pcd import *
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_32
cs=Cs(CS_ARCH_X86,CS_MODE_32)
for path in root.glob('Robin5*.dump/**/*TE image section/body.bin'):
 code=path.read_bytes()
 sig=bytes.fromhex('8db540f7ffffe8')
 if sig not in code:continue
 i=code.index(sig)
 base=unpack_from('<Q',code,16)[0]+unpack_from('<H',code,6)[0]-40
 entry=code.rfind(bytes.fromhex('558bec'),0,i)
 pointer=pack('<I',base+entry)
 desc=code.index(pointer)
 print(path.parents[1].name,hex(entry),hex(desc-8),code[desc-8:desc-4].hex(),code.count(pack('<I',base+desc-8)))
 def target(j):return j+5+unpack_from('<i',code,j+1)[0]
 setter=target(i+6)
 actions=target(i+20)
 assert code[actions:actions+6]==bytes.fromhex('558bec83ec40')
 b=0x100000
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(b,0x30000)
 u.mem_write(b,code)
 u.mem_map(0x10000,0x40000)
 fp=0x30000
 buf=fp-0x8c0
 def watch(u,kind,a,n,v,_):reads.update(range(a-buf,a-buf+n))
 u.hook_add(UC_HOOK_MEM_READ,watch,begin=buf,end=buf+len(fallback)-1)
 def intercept(u,a,n,_):
  sp=u.reg_read(UC_X86_REG_ESP)
  if a-b>=setter:
   writes.append(unpack_from('<II',u.mem_read(sp,8)))
  else:events.append(a-b)
  u.reg_write(UC_X86_REG_EAX,0)
  u.reg_write(UC_X86_REG_EIP,a+n)
 for start,end in [(setter,setter+0x800),(actions,actions+0x105b)]:
  for ins in cs.disasm(code[start:end],start):
   if ins.mnemonic=='ret':break
   if ins.mnemonic=='call' and (start==setter or target(ins.address)==actions+0x1240):
    u.hook_add(UC_HOOK_CODE,intercept,begin=b+ins.address,end=b+ins.address)
 for mode in ('fallback','gfx','controller','actions'):
  data=bytearray(fallback)
  if mode=='gfx':data[0x6a4]=1
  if mode=='controller':data[0x25d]=1
  if mode=='actions':
   for k in range(6):data[0x789+50*k]=1;data[0x78b+50*k]=0
  u.mem_write(buf,bytes(data))
  u.reg_write(UC_X86_REG_EBP,fp)
  u.reg_write(UC_X86_REG_ESP,fp-0x1000)
  reads=set();writes=[];events=[]
  u.emu_start(b+i,b+i+28,count=30000)
  assert u.reg_read(UC_X86_REG_EIP)==b+i+28
  print(path.parents[1].name,mode,len(reads),len(writes),len(events),[x for x in writes if x[0]==130],flush=True)
  assert not reads.intersection(range(0x69e,0x6bf))
  if mode=='fallback':baseline=writes; assert len(writes)==51
  if mode=='gfx':assert writes==baseline
  if mode=='controller':assert (130,1) in writes
  if mode=='actions':assert len(events)==6
