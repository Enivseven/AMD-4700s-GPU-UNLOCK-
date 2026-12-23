from pathlib import Path
import struct
from unicorn import *
from unicorn.x86_const import *
for name in ['4700s-c0a','4700s-c03','Robin5']:
 d=next(Path('extracted/uefi').glob(name+'*.dump/**/*AmdNbioBaseARIPei/*TE image section/body.bin')).read_bytes()
 b=struct.unpack_from('<Q',d,16)[0]+int.from_bytes(d[6:8],'little')-40
 i=d.index(bytes.fromhex('ff50045933c984c00f94c1'))
 word=lambda p:struct.unpack_from('<I',d,p)[0]
 func=i+25+struct.unpack_from('<i',d,i+21)[0]
 loop=d.index(bytes.fromhex('0fb60b33c08945d8'),func)
 u=Uc(UC_ARCH_X86,UC_MODE_32)
 u.mem_map(b&~4095,0x30000)
 u.mem_write(b,d)
 u.mem_map(0x10000,0x20000)
 def hook(u,a,n,_):
  if d[a-b:a-b+2] in (bytes.fromhex("8506"),bytes.fromhex("850e")):
   pos=u.reg_read(UC_X86_REG_ESI)-b
   assert pos==rows[-1]+1
   masks[rows[-1]]=word(pos)
  if a==b+loop:rows.append(u.reg_read(UC_X86_REG_EBX)-b)
  if n==5 and d[a-b]==232:
   calls.append((u.reg_read(UC_X86_REG_EBX)-b,a-b-func))
   u.reg_write(UC_X86_REG_EAX,0)
   u.reg_write(UC_X86_REG_EIP,a+n)
 u.hook_add(UC_HOOK_CODE,hook)
 for off in (12,28,40):
  table=word(i+off)
  results={}
  masks={}
  for flags in [0,1,0xfa0000c2,0xfa0000c3]:
   rows=[];calls=[]
   u.reg_write(UC_X86_REG_EAX,table)
   u.reg_write(UC_X86_REG_ESP,0x29000)
   u.mem_write(0x29000,struct.pack('<III',0x10000,0x20000,flags))
   u.emu_start(b+func,0x10000,count=30000)
   assert u.reg_read(UC_X86_REG_EIP)==0x10000
   results[flags]=set(calls)
  print(name,hex(table),len(rows))
  for j in (0,0xfa0000c2):
   for r,t in sorted(results[j+1]^results[j]):
    print(hex(j),hex(r),hex(t),d[r:r+18].hex())
  print("tested",len(masks),"masks",sorted(set(map(hex,masks.values()))))
  assert all(m==1 for m in masks.values() if m&1)
  assert {r for r,t in results[1]^results[0]}=={r for r,m in masks.items() if m&1}
  assert results[1]^results[0]==results[0xfa0000c3]^results[0xfa0000c2]
  targets=[0x101234c4,0x1012349c,0x101234e8,0x101234cc,0x101234d8,0x1013400c]
  from prox_batch import targets as prox
  targets=sorted(set(targets)|set(prox))
  for r,end in zip(rows,rows[1:]+[rows[-1]+18]):
   for target in targets:
    if struct.pack('<I',target) in d[r:end]:
     print("overlap",hex(target),hex(r),hex(masks.get(r,0)),d[r:end].hex())
  if name=='4700s-c0a':
   for r in rows:
    if d[r] not in (3,4):continue
    space,target,clear,setbits=struct.unpack_from('<BIII',d,r+(5 if d[r]==4 else 1))
    if target in targets:print('RMW',space,*map(hex,(target,clear,setbits,masks.get(r,0))))
