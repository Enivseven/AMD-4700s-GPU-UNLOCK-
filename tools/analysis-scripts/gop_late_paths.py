"""Conservative direct paths in Robin5 after ASIC post. No indirect target inference."""
from pathlib import Path
from capstone import *
from capstone.x86 import *
from collections import deque
d=next(Path('extracted/uefi').glob('Robin5*.dump/**/*DFD5316F*/body.bin')).read_bytes()
cs=Cs(CS_ARCH_X86,CS_MODE_64)
cs.detail=True
q=deque([(0x2971,())])
seen=set()
while q:
 pc,path=q.popleft()
 if pc in seen:continue
 seen.add(pc)
 i=next(cs.disasm(d[pc:pc+15],pc,1),None)
 if not i or i.mnemonic=='int3':
  print('gap',hex(pc));continue
 if i.group(CS_GRP_RET):continue
 if any(o.type==X86_OP_MEM and o.mem.disp==0x100 for o in i.operands):
  print('field',hex(pc),i.mnemonic,i.op_str)
 if i.group(CS_GRP_CALL) or i.group(CS_GRP_JUMP):
  if i.operands[0].type==X86_OP_IMM:
   t=i.operands[0].imm
   p=path+(pc,t)
   if t in (0x7aa4,0xb508,0x738c,0x7a3c,0x7a70):
    print('target',hex(t),'via',*map(hex,p)); 
   else:q.append((t,p if i.group(CS_GRP_CALL) else path))
  else:print('indirect',hex(pc),i.op_str,*map(hex,path))
 if i.mnemonic!='jmp':q.append((pc+i.size,path))
print('instructions',len(seen))
assert 0x2d73 in seen
# EDX manually traced at each call site. bd32 has two incoming argument paths.
import sys,subprocess
roots={0x2d5a:6,0x717d:75,0x9172:50,0xb4cf:35,0xb4af:23,0x9295:76,0x7c28:56,0x90d2:4,0x53c6:79,0xbcb9:46,0xbd32:12,0xb842:78,0xbcfd:46,0x8e83:9,0xb776:54}
assert set(roots)=={i for i in seen if d[i]==232 and i+5+int.from_bytes(d[i+1:i+5],'little',signed=True)==0x7aa4}
pending=set(roots.values())|{46}
done=set()
while pending:
 t=min(pending);pending.remove(t);done.add(t)
 rows=[r.split() for r in subprocess.check_output([sys.executable,'scripts/atom16_cfg.py',str(t)],text=True).splitlines()]
 calls={int(r[3][2:],16) for r in rows if r[1]=='calltable'}
 print('ATOM',t,len(rows),'calls',sorted(calls),'regblocks',sorted({r[3] for r in rows if r[1]=='setregblock'}))
 for pc,op,arg,raw,_ in rows:
  b=bytes.fromhex(raw)
  for role,pos in [("reg",2)] if arg=="ATOM_ARG_REG" else []:
   index=int.from_bytes(b[pos:pos+2],"little")
   if 0x2800<=index<0x2c00: print("GC_operand",t,pc,op,hex(index*4))
  if (arg.startswith("ATOM_ARG_") or op in ("switch","setfbbase")) and op not in ("clear","shift_left","shift_right") and b[1]&7==0:
   pos=2+(2 if arg=="ATOM_ARG_REG" else int(arg.startswith("ATOM_ARG_")))
   if op=="mask":pos+=[4,2,2,2,1,1,1,1][b[1]>>3&7]
   index=int.from_bytes(b[pos:pos+2],"little")
   if 0x2800<=index<0x2c00:print("GC_source",t,pc,op,hex(index*4))
 pending.update(calls-done)
print('closure',sorted(done))
