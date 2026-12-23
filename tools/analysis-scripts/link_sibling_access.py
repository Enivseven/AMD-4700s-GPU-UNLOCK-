"""Scan direct base references for P5 handshake offsets in type 8 bodies."""
from pathlib import Path
import struct
targets={0x100b008,0x100b00c,0x100b018,0x100b034,0x1109dec,0x1133114}
files=list(Path('extracted/smu/body').glob('*0x8*body.bin'))+list(Path('extracted/psp').glob('*/SMU_OFFCHIP_FW~0x8*'))
seen=set()
for f in sorted(files):
 d=f.read_bytes() if f.name.endswith('.body.bin') else f.read_bytes()[256:256+262144]
 if d in seen:continue
 seen.add(d)
 pool={i:x for i in range(0,len(d)-3,4) if (x:=struct.unpack_from('<I',d,i)[0])%4==0 and any(0<=t-x<=1020 for t in targets)}
 print(f.name,'halfwords',[d.count(struct.pack('<I',v)) for v in [0x7576,0x7570]],'bases',list(map(hex,pool.values())))
 hits=set()
 for pc in range(len(d)-2):
  if d[pc]&15!=1:continue
  ptr=((pc+3)&~3)+4*(int.from_bytes(d[pc+1:pc+3],'little')-65536)
  if ptr not in pool:continue
  reg=d[pc]>>4
  for i in range(pc+3,min(len(d)-2,pc+128)):
   if d[i]&15!=2 or d[i+1] not in (0x20+reg,0x60+reg):continue
   addr=pool[ptr]+d[i+2]*4
   if addr in targets:
    print(hex(pc),hex(i),'R' if d[i+1]<64 else 'W',hex(addr))
    hits.add(addr)
 if '0.58.' in f.name:assert {0x100b00c,0x100b034,0x1133114}<=hits
 if '0.4D.' in f.name:assert {0x100b008,0x100b018,0x1109dec}<=hits
