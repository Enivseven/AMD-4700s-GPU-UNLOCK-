"""Perturb only the delay operand in transient interpreter input, never write ROM files."""
import gop_compare_commands as g,contextlib,io,re,runpy
from pathlib import Path
src=Path('sources/atomfirmware-v6.12.h').read_text().split('struct atom_master_list_of_command_functions_v2_1{')[1].split('};')[0]
assert re.findall(r'uint16_t\s+(\w+);',src)[78]=='processauxchanneltransaction'
with contextlib.redirect_stdout(io.StringIO()):
 lookup=runpy.run_path('scripts/gop_dcn_map.py')['lookup']
orig=g.rom
assert orig[0xd064:0xd067]==bytes.fromhex('51325b')
class Poll(Exception):pass
def test(args,delay,step):
 count=0
 def tick(t,e):
  nonlocal count
  count+=1
  if count==2:
   assert t[-1]==78
   assert [a for w,a,v in e[-8:] if w]==[0x15060,0x15064,0x15068,0x150d0,0x150d4,0x150d8]
  if count>3:raise Poll
  return step if count==3 else 0
 try:
  g.rom=orig[:0xd065]+bytes([delay])+orig[0xd066:]
  with contextlib.redirect_stdout(io.StringIO()):g.run(*args,-2,0,clock_model=tick)
 except Poll:return False
 finally:g.rom=orig
 assert count==3
 return True
for a in [0x15060,0x15064,0x15068,0x150d0,0x150d4,0x150d8]:print(hex(a),lookup(a))
for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 for delay in (1,25,50,100):
  for step in (delay*100-1,delay*100):
   done=test(args,delay,step)
   print(args[0],delay,step,done,flush=True)
   assert done==(step==delay*100)
snap={int(row.split()[1],16)-0x1100000 for row in Path('logs/xtensa/p5-snapshot.txt').read_text().splitlines()[1:]}
for args in [('Robin5',0x7aa4,0xe0f8,0xb5cf,0xb655),('4700s-c03',0x7cd4,0xe768,0xb998,0xba22)]:
 for seed in (0,0xffffffff):
  with contextlib.redirect_stdout(io.StringIO()):
   tables,events,_=g.run(*args,-1,0,initial_regs={0x3b108:seed})
  samples=[v for w,a,v in events if not w and a==0x3b108]
  hits={a for w,a,v in events if w and a in snap}
  assert samples==[seed] and len(hits)==52 and 78 not in tables
  print(args[0],'early path clock sample',hex(seed),'snapshot targets',len(hits),tables)
