from pathlib import Path
import struct,capstone as c
md=c.Cs(c.CS_ARCH_X86,c.CS_MODE_32)
root=Path('extracted/uefi')
def batch(p):
 d=p.read_bytes()
 b=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 a=b+d.index(bytes.fromhex('6811c0000068c03fffff68d0341210'))
 stack=[]
 out={}
 for x in md.disasm(d[a-b:a-b+300],a):
  if x.mnemonic=='push':
   stack.append(0 if x.op_str=='edi' else int(x.op_str,0)&0xffffffff)
  elif x.mnemonic=='call':
   assert x.op_str=='0x9e33dfa' and len(stack)==3
   val,mask,target=stack
   out[target]=(mask,val)
   stack=[]
   if len(out)==12:return out
 raise ValueError(p)
batches=[batch(p) for p in root.glob('*4800S*.dump/**/*AmdNbioGfxPROXPei/*TE image section/body.bin')]
assert len(batches)==2 and batches[0]==batches[1]
targets=batches[0]
if __name__=='__main__':
 for t,(m,v) in targets.items():
  print(hex(t),hex(m),hex(v))
  for prefix in ('4700s-c0a','4700s-c03','Robin5'):
   hits=[]
   for p in root.glob(prefix+'*.dump/**/*TE image section/body.bin'):
    d=p.read_bytes()
    if struct.pack('<I',t) in d:hits.append(p.parent.parent.name)
   print(prefix,hits)
if __name__=='__main__':
 for line in Path('logs/base-tables.txt').read_text().splitlines():
  if not line.startswith('RMW '):continue
  space,t,clear,v,flag=map(lambda x:int(x,0),line.split()[1:])
  if t not in targets:continue
  m,setval=targets[t]
  common=((~m)|setval)&(clear|v)
  print('common bits',hex(t),hex(common),'opposed',hex(common&(setval^v)))
 for prefix in ('4700s-c0a','4700s-c03','Robin5'):
  d=next(root.glob(prefix+'*.dump/**/*AmdNbioPcieARIPei/*TE image section/body.bin')).read_bytes()
  i=d.index(bytes.fromhex('84c0742e6a046afb689c341210'))
  for x in md.disasm(d[i:i+50],i):print(prefix,hex(x.address),x.mnemonic,x.op_str)
