"""Replay selected x86-64 fragments, stopping before any kernel reservation call."""
from unicorn import *
from unicorn.x86_const import *
from pathlib import Path
import struct,json,subprocess,hashlib
p,=Path('logs/ssd-evidence').glob('*.ko');d=p.read_bytes()
assert hashlib.sha256(d).hexdigest()=='b2a45a000618edd4151488d9f5673e8280e5374bc5b9e286de41bc65eac5e260'
def obj(*args):return subprocess.check_output(['objdump',*args,str(p)],text=True)
rel=obj('-r','-j','.rodata')
assert '000000000003a2c8 R_X86_64_64       .text+0x00000000000eb030' in rel
assert '000000000003a2c0 R_X86_64_64       .text+0x00000000000eb0a0' in rel
assert 0x2d280+0xeb030==0x1182b0 and 0x2d280+0xeb0a0==0x118320
asm=''.join(obj('-dr','--start-address='+hex(a),'--stop-address='+hex(b)) for a,b in [(0x1182b0,0x118386),(0x11c250,0x11c3f1),(0x50f60,0x50fe3)])
assert '50f9a: R_X86_64_PLT32\tarch_io_reserve_memtype_wc' in asm
Path('disassembly/donor-wc-replay.asm').write_text(asm)
u=Uc(UC_ARCH_X86,UC_MODE_64);u.mem_map(0,0x400000)
u.mem_write(0x2d280,d[0x36a08:0x36a08+0x110000])
dev=0x200000
def put(a,v):u.mem_write(a,struct.pack('<Q',v))
put(dev+0x51328,0x310000);put(0x310000,0x1260)
put(dev+0x16680,0x320000);put(0x320008,0x1182b0)
def run(a,b):
 try:u.emu_start(a,b,count=100)
 except Exception:
  print(hex(u.reg_read(UC_X86_REG_RIP)),hex(u.reg_read(UC_X86_REG_RBX)))
  raise
 assert u.reg_read(UC_X86_REG_RIP)==b
def getter(a,call,end,vals):
 saved=u.reg_read(UC_X86_REG_RBX)
 u.reg_write(UC_X86_REG_RDI,dev);run(a+9,call)
 off=4*u.reg_read(UC_X86_REG_ESI)
 u.reg_write(UC_X86_REG_EAX,vals[off]);run(call+5,end)
 u.reg_write(UC_X86_REG_RBX,saved)
 return u.reg_read(UC_X86_REG_RAX)
capt=json.loads(Path('logs/ssd-evidence/paired-mmhub-gfxhub-fb-readonly.json').read_text())
for name,data in capt.items():
 for mode in ('recorded','offset_only','location_only') if name=='0x13fd' else ('recorded',):
  vals={int(k,0):int(v,0) for k,v in data.items()}
  if mode=='offset_only':vals[0xa5ac]=0x450
  if mode=='location_only':vals[0xa600]=0xf400
  gpu=getter(0x118320,0x118356,0x11836e,vals)
  u.reg_write(UC_X86_REG_RBX,dev);u.reg_write(UC_X86_REG_EAX,vals[0x378c])
  run(0x11c270,0x11c28d)
  run(0x11c2db,0x11c2f2)
  assert u.reg_read(UC_X86_REG_RAX)==0x1182b0
  cpu=getter(0x1182b0,0x1182e6,0x1182f1,vals)
  run(0x11c2f7,0x11c30c)
  u.reg_write(UC_X86_REG_RDI,dev);run(0x50f71,0x50f99)
  addr=u.reg_read(UC_X86_REG_RDI);size=u.reg_read(UC_X86_REG_RSI)
  assert addr==cpu==vals[0xa5ac]<<24 and size==vals[0x378c]<<20 and gpu==(vals[0xa600]&0xffffff)<<24
  print(name,mode,'CPU WC args',hex(addr),hex(size),'GPU base',hex(gpu),'GPU end exceeds 48 bits',gpu+size>2**48)
# Journal BAR fixture plus separate paired capture. No XGMI displacement.
vals={int(k,0):int(v,0) for k,v in capt['0x13fd'].items()}
put(dev+8,0x330000);put(0x3303c8,0xb0000000);put(0x3303d0,0xbfffffff)
put(0x320000,0x118320);put(dev+0x692,2)
u.reg_write(UC_X86_REG_RSP,0x380000)
for flag in (0,8):
 put(dev+0x55a60,flag)
 u.reg_write(UC_X86_REG_RBX,dev);u.reg_write(UC_X86_REG_EAX,256)
 run(0x11c270,0x11c28d);run(0x11c29c,0x11c3de);run(0x11c3de,0x11c3ec)
 if flag:run(0x11c2db,0x11c30c)
 else:
  run(0x11c2db,0x11c2f2)
  getter(0x1182b0,0x1182e6,0x1182f1,vals)
  run(0x11c2f7,0x11c30c)
 run(0x11c331,0x11c33e)
 assert u.reg_read(UC_X86_REG_RAX)==0x118320
 getter(0x118320,0x118356,0x11836e,vals)
 run(0x11c343,0x11c35e);run(0x11c363,0x11c370)
 placement=u.reg_read(UC_X86_REG_RDX)
 run(0x11c39c,0x11c3aa)
 assert u.reg_read(UC_X86_REG_RAX)==0x1182b0
 getter(0x1182b0,0x1182e6,0x1182f1,vals)
 run(0x11c3af,0x11c3ca)
 vm=int.from_bytes(u.mem_read(dev+0xe4f0,8),'little')
 u.reg_write(UC_X86_REG_RDI,dev);run(0x50f71,0x50f99)
 wc=u.reg_read(UC_X86_REG_RDI)
 assert placement==0xffffff000000 and vm==0xffffffff000000
 assert wc==(0xb0000000 if flag else vm)
 print('passthrough',bool(flag),'WC, placement, VM',*map(hex,(wc,placement,vm)))
