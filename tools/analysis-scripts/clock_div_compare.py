"""Offline UEFI ATOM execution and isolated Linux division handler tail."""
from gop_compare_commands import run
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
import struct,subprocess,re,io,contextlib
ko,=Path('logs/ssd-evidence').glob('*.ko')
def obj(*args):return subprocess.check_output(['objdump',*args,str(ko)],text=True)
text=int(next(l.split()[5] for l in obj('-h').splitlines() if l.split()[1:2]==['.text']),16)
base=int(next(l.split()[1] for l in subprocess.check_output(['readelf','-sW',str(ko)],text=True).splitlines() if l.endswith(' opcode_table')),16)
assert re.search(rf'^{base+39*16:016x}\s+R_X86_64_64\s+\.text\+0x0*19fb0$',obj('-r','-j','.rodata'),re.M)
asm=obj('-dr','--start-address=0x47230','--stop-address=0x47319')
Path('disassembly/clock-div.asm').write_text(asm)
u=Uc(UC_ARCH_X86,UC_MODE_64)
u.mem_map(0x47000,0x1000)
u.mem_map(0x80000,0x1000)
u.mem_write(0x472d1,ko.read_bytes()[text+0x472d1-0x2d280:text+0x4730a-0x2d280])
u.mem_write(0x80000,struct.pack('<Q',0x80100))
for val in (0,128,1,50,127,0xffffffff):
 den=50*(val&127)
 u.mem_write(0x80148,b'\xff'*8)
 for reg,v in [(UC_X86_REG_RBX,0x80000),(UC_X86_REG_R12D,44000),(UC_X86_REG_EAX,den)]:u.reg_write(reg,v)
 u.emu_start(0x472d1,0x472ea if den else 0x4730a,count=20)
 pair=struct.unpack('<II',u.mem_read(0x80148,8))
 assert pair==(divmod(44000,den) if den else (0,0))
 print('Linux',hex(val),den,pair)
 for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
  log=io.StringIO()
  try:
   with contextlib.redirect_stdout(log):run(*args,-1,0,initial_regs={0x15c:val,0x160:11})
  except UcError as e:
   assert e.errno==UC_ERR_EXCEPTION and not den
   print('exception',log.getvalue().splitlines()[0])
  else:
   assert den
   print(args[0],'completed')
