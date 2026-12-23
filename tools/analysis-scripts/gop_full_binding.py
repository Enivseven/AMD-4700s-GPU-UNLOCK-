"""Offline UEFI Driver Binding Supported() entry through RET. Never call Start()."""
from pathlib import Path
from struct import pack,unpack_from
from collections import defaultdict
from hashlib import sha256
from unicorn import Uc,UC_ARCH_X86,UC_MODE_64,UC_HOOK_CODE
from unicorn.x86_const import *
groups=defaultdict(list)
for folder in Path('extracted/uefi').glob('*.dump'):
 p,=folder.glob('**/*DFD5316F*/body.bin')
 groups[p.read_bytes()].append(folder.name)
assert sorted(map(len,groups.values()))==[8,12]
rom=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
pcir=unpack_from('<H',rom,24)[0]
assert rom[pcir:pcir+8]==b'PCIR'+pack('<HH',0x1002,0x13fe)
base=0x100000;bs=0x120000;pci=0x122000;stack=0x150008
stop=0x140000;op=stop+8;rd=stop+16;cl=stop+24
for d,folders in groups.items():
 old=len(folders)==8
 entry,start,bsvar,chosen=(0x15b4,0x17b8,0xe848,0xe770) if old else (0x15d8,0x1830,0xe1b8,0xe0f0)
 binding=d.index(pack('<QQ',entry,start))
 print(sha256(d).hexdigest(),len(folders),hex(binding))
 u=Uc(UC_ARCH_X86,UC_MODE_64);u.mem_map(base,0x60000)
 put=lambda a,v:u.mem_write(a,pack('<Q',v))
 get=lambda a:int.from_bytes(u.mem_read(a,8),'little')
 u.mem_write(base,d);put(base+bsvar,bs);put(bs+0x118,op);put(bs+0x120,cl);put(pci+0x30,rd)
 for a in (op,rd,cl):u.mem_write(a,b'\xc3')
 def hook(u,a,n,_):
  if a==op:
   steps.append('open');put(u.reg_read(UC_X86_REG_R8),pci)
  elif a==rd:
   steps.append('pci');ptr=get(u.reg_read(UC_X86_REG_RSP)+40)
   u.mem_write(ptr,pack('<HH',0x10de if dev==0x128b else 0x1002,dev)+bytes(60))
  elif a==cl:steps.append('close')
  else:return
  u.reg_write(UC_X86_REG_RAX,0)
 u.hook_add(UC_HOOK_CODE,hook)
 for first in (None,0x6860,0x128b):
  for target in (0x13fd,0x13fe):
   for present in (False,True):
    put(base+chosen,0)
    for dev in ([first,target] if first else [target]):
     steps=[];handle=0x130000+dev
     # PCIR-only positive control for an ID in both tables, confined to emulator memory.
     u.mem_write(0x110000,rom)
     if dev==0x6860:u.mem_write(0x110000+pcir+6,pack('<H',dev))
     put(pci+0x98,0x110000 if (present and dev!=0x128b) or dev==0x6860 else 0)
     put(stack,stop)
     for r,v in [(UC_X86_REG_RSP,stack),(UC_X86_REG_RCX,base+binding),(UC_X86_REG_RDX,handle),(UC_X86_REG_R8,0)]:u.reg_write(r,v)
     u.emu_start(base+entry,stop,count=20000)
     status=u.reg_read(UC_X86_REG_RAX)
     print(first,hex(dev),present,hex(status),steps,hex(get(base+chosen)))
     assert u.reg_read(UC_X86_REG_RIP)==stop
     prior=first==0x6860 and dev==target
     assert steps==([] if prior else ['open','pci','close'])
     ok=dev==0x6860 or (not old and present and not prior and dev==target)
     assert status==(0 if ok else 0x8000000000000003)
     assert get(base+chosen)==(0x136860 if prior else handle if ok else 0)
