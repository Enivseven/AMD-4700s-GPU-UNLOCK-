"""Offline cross-check of P3 command tables against captured VFCT and passive readings."""
import struct
from pathlib import Path
out=Path(__file__).parent
def read(n):
 lines=(out/f'round54-{n}.txt').read_text().splitlines()
 return {int(i,0):int(v,0) for k,i,v in map(str.split,lines[1:])}
r=read('bc250')
local=read('4700s')
p3,=Path('extracted/atom').glob('bc250-3-00-bin*.rom')
rom=p3.read_bytes()
vf=Path('logs/live-bios/bc250-reference-vfct-dec08.bin').read_bytes()
off=struct.unpack_from('<I',vf,52)[0]+28
live=vf[off:off+len(rom)]
def word(b,i):return struct.unpack_from('<H',b,i)[0]
for slot in [0,26,25,22,6,24,61]:
 def table(b):
  cmd=word(b,word(b,0x48)+0x1e)
  pos=word(b,cmd+4+slot*2)
  size=word(b,pos)
  assert size>=7 and pos+size<=len(b)
  return pos,b[pos:pos+size]
 assert table(rom)==table(live)
 pos,data=table(rom)
 print(f'slot {slot} offset={pos:#x} bytes={len(data)} identical')
assert rom[0xa54f:0xa557]==bytes.fromhex('0d 05 53 00 00 02 00 00')
assert r[7]&512 and not local[7]&512
for addr in [0xa7e6,*range(0xaab5,0xaae5,8)]:
 op,reg,val=struct.unpack_from('<HHI',rom,addr)
 assert op==0x501 and r[reg]==val
 print(f'ROM {addr:#x} dword={reg:#x} value={val:#x} match')
a,b,c=r[11],r[12],r[13]
den=(a&127)*50
t=((c>>16)&255)-2
assert den and t>=0
bank=(r[0x2770]>>1)&127
timeout=(r[0x2a07]>>20)&127
for name,x,y in [('bank_request_limit',b,(r[0x2770]>>8)&63),('write_threshold',t*3//32,(r[0x2a07]>>12)&63),('burst_data',((c>>24)-12)//4,(r[0x2af4]>>8)&127)]:
 print(name,x,y)
 assert x==y
def bounds(q,m):
 return (q*den+m-1)//m,((q+1)*den-1)//m
u,v=bounds(bank,b*4)
w,z=bounds(timeout,t*10//64)
lo,hi=max(u,w),min(v,z)
assert lo<=hi
print('bank cycles',bank,'write timeout',timeout,'denominator',den)
print('consistent range for floor(indexed input / 10)',lo,hi)
print('raw input interval',lo*10,hi*10+9)
assert all(local[i]==0 for i in [11,12,13])
