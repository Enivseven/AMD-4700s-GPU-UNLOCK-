"""Align ABL4 using diagnostic string refs, including mode-2 branch."""
from pathlib import Path
import zlib,hashlib
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
for p in sorted(Path('extracted/psp').glob('*/ABL4~*')):
 b=zlib.decompress(p.read_bytes()[256:])
 def ref(txt):
  dest=b.index(txt)-2
  hits=[i for i in range(dest-1024,dest,2) if b[i+1]==0xa2 and ((i+4)&~3)+4*b[i]==dest]
  assert len(hits)==1,(p,hits)
  return hits[0]
 test=ref(b'ABL Memory Test')
 follow=ref(b'AGESA MEM - Memory channel programed')
 resume=ref(b'Resume from S3, Skip Memory Test')
 def dis(a,z):return list(md.disasm(b[a:z],a))
 guard=dis(test-10,test)
 assert [(x.mnemonic,x.op_str) for x in guard[:2]]==[('ldr','r0, [sp, #4]'),('cmp','r0, #2')]
 assert guard[2].mnemonic=='beq'
 target=int(guard[2].op_str[1:],0)
 for _ in range(3):
  op=dis(target,target+4)[0]
  if op.mnemonic!='b':break
  target=int(op.op_str[1:],0)
 assert target==resume-4
 ins=dis(test,follow)
 calls=[x for x in ins if x.mnemonic=='bl']
 check=next(x for x in ins if x.mnemonic=='cmp' and x.op_str=='r4, #9')
 print(p.parent.name,hex(test),hex(resume),hex(follow),len(calls),hex(check.address-calls[2].address-4))
