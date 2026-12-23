"""Simulate scratch page conversion. Stop before each external call."""
from donor_wc_replay import *
Path('disassembly/donor-translation.asm').write_text(''.join(obj('-dr',f'--start-address={a}',f'--stop-address={b}') for a,b in [(0x8d620,0x8d679),(0x119318,0x1193c0)]))
for name,row in capt.items():
 size=int(row['0x378c'],16)<<20
 for label,loc,off in [('GC',0xa600,0xa5ac),('MM assumption',0x6a1b0,0x6a15c)]:
  base=(int(row[hex(loc)],16)&0xffffff)<<24
  offset=int(row[hex(off)],16)<<24
  put(dev+0xc38,base);put(dev+0xe4f0,offset)
  for delta in (0,0x1000,size-4096):
   put(dev+0xfd00,base+delta)
   u.reg_write(UC_X86_REG_RBX,dev)
   run(0x119318,0x119322);run(0x8d629,0x8d63a)
   pa=u.reg_read(UC_X86_REG_RAX)
   run(0x119327,0x11937f)
   low=u.reg_read(UC_X86_REG_EDX)
   run(0x119384,0x11938f)
   high=u.reg_read(UC_X86_REG_EDX)
   assert pa==offset+delta==(high<<44|low<<12)
   print(name,label,'MC',hex(base+delta),'PA',hex(pa),'default page args',hex(low),hex(high))
