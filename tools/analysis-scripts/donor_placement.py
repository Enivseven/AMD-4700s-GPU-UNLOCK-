from donor_wc_replay import *
start,end=0x9ebf10,0x9ec19f
Path('disassembly/donor-placement.asm').write_text(obj('-dr',f'--start-address={start}',f'--stop-address={end}'))
u.mem_map(0x9eb000,0x2000)
o=0x36a08+start-0x2d280
u.mem_write(start,d[o:o+end-start])
for field,pc,target,value in [(0x9ebf1f,0x9ebf23,0x300000,4096),(0x9ebf30,0x9ebf34,0x300008,0)]:
 u.mem_write(field,struct.pack('<i',target-pc));put(target,value)
g=dev+0xbe8
for name,row in capt.items():
 size=int(row['0x378c'],16)<<20
 mm=int(row['0x6a1b0'],16)<<24
 top=(int(row['0x6a1b4'],16)+1)<<24
 print(name,'MM span MiB',(top-mm)>>20,'size MiB',size>>20)
 for mode,base in [('GC',(int(row['0xa600'],16)&0xffffff)<<24),('MM hypothesis',mm)]:
  for off,v in [(0x10,size),(0x78,size),(0x18,size),(0x38,1<<30),(0x88,2**48-1),(0x2154,0)]:put(g+off,v)
  def args(x):
   for r,v in [(UC_X86_REG_RDI,dev),(UC_X86_REG_RSI,g),(UC_X86_REG_RDX,x)]:u.reg_write(r,v)
  args(base);run(0x9ebf19,0x9ebf94)
  assert u.reg_read(UC_X86_REG_R9)==size>>20
  args(0);run(0x9ec0b9,0x9ec10f)
  room=2**47-(((base+size-1+(1<<32))>>32)<<32)
  assert u.reg_read(UC_X86_REG_R13)==room%2**64
  run(0x9ec10f,0x9ec19a)
  a,b,v,w=struct.unpack('<4Q',u.mem_read(g+0x40,32))
  assert (v,w)==(base,base+size-1) and b-a+1==1<<30
  print(mode,'VRAM',hex(v),hex(w),'GART',hex(a),hex(b),'above-space arithmetic wrapped',room<0)
