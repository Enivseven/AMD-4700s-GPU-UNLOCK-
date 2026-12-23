"""Synthetic PCI page, native DXE reads only. No host device accesses."""
from pathlib import Path
from unicorn import *
from unicorn.x86_const import *
from struct import pack
import json
logs=Path('logs/ssd-evidence')
events=[json.loads(s) for s in (logs/'combined-c03-gate-run.jsonl').read_text().splitlines()]
frames=[r for r in events if 'values' in r]
assert [r['event'] for r in frames]==['baseline','prepared','combined','restored']
print(events[0])
for k in frames[0]['values']:
 v=[r['values'][k] for r in frames]
 print(k,*v)
pair=json.loads((logs/'paired-mmhub-gfxhub-fb-readonly.json').read_text())
for dev,v in pair.items():
 print(dev,'MM/GFX pairs',[(v[a],v[b]) for a,b in [('0x6a15c','0xa5ac'),('0x6a1b0','0xa600'),('0x6a1b4','0xa604')]])
for p in sorted(Path('extracted/uefi').glob('*.dump/**/*AmdNbioSmuV10Dxe/*image section/body.bin')):
 d=p.read_bytes()
 entry=d.index(bytes.fromhex('81cbb800000083e5fc'))-0x29
 assert d[entry:entry+5]==bytes.fromhex('48895c2408')
 b=0x100000
 u=Uc(UC_ARCH_X86,UC_MODE_64)
 u.mem_map(b,0x50000)
 u.mem_write(b,d)
 page=0xe0000000
 u.mem_map(page,4096)
 def bus(u,access,a,size,value,_):
  assert size==4
  if access==UC_MEM_WRITE:
   assert a==page+0xb8
   indices.append(value)
  else:
   assert a==page+0xbc
   u.mem_write(a,raw[indices[-1]-key:indices[-1]-key+4])
 u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,bus,begin=page,end=page+4095)
 n=0
 for key in [0x89bc,0x89c0,0x8008,0xa600]:
  for raw in [bytes(8),b'\xff'*8,bytes.fromhex('0123456789abcdef')]:
   for delta in range(4):
    indices=[]
    for reg,val in [(UC_X86_REG_RCX,b+0x18000),(UC_X86_REG_RDX,4),(UC_X86_REG_R8,key+delta),(UC_X86_REG_R9,b+0x20000),(UC_X86_REG_RSP,b+0x40008)]:
     u.reg_write(reg,val)
    u.mem_write(b+0x40008,pack('<Q',b+0x30000))
    u.mem_write(b+0x20000,b'\xa5'*4)
    u.emu_start(b+entry,b+0x30000,count=500)
    assert u.reg_read(UC_X86_REG_RIP)==b+0x30000
    assert indices==([key,key+4] if delta else [key])
    assert u.reg_read(UC_X86_REG_RAX)==0 and u.mem_read(b+0x20000,4)==raw[delta:delta+4]
    n+=1
 print(p.parts[2],hex(entry),n)
