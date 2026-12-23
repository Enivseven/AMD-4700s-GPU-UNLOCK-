from pathlib import Path
import struct
d=Path('extracted/smu/comparison/prox4800.body.bin').read_bytes()
ops={int(a,16):s for a,n,s in (l.split('\t') for l in Path('logs/xtensa/prox4800-events.instructions.tsv').read_text().splitlines()[1:])}
def word(x):return struct.unpack_from('<I',d,x)[0]
for tab in (0x12ae0,0x12b00):
 print('callbacks',hex(tab),*[hex(word(tab+i)) for i in [0,4]])
for pc in [0x27a0e,0x27a1b,0x27a2b,0x27a3b,0x27a50]:
 ptr=word(int(ops[pc].split()[-1],16))
 n=int(ops[pc+3].split()[-1],16)
 print(hex(pc),hex(ptr),n,d[ptr:ptr+n*3].hex(' ',3))
for pc,s in {0x27a0b:'call8 0x000280b4',0x280d2:'beqi a9, 0x2, 0x000280e2',0x280d5:'beqi a9, 0x1, 0x000280e2',0x37d5f:'movi.n a2, 0x0',0x37d67:'movi.n a2, 0x0',0x280ea:'movi.n a10, 0x1',0x280ec:'call8 0x00027f80',0x2819d:'movi.n a10, 0x2',0x2819f:'call8 0x00027f80',0x27f86:'s8i a2, a3, 0x0'}.items():assert ops[pc]==s
assert word(0x150ec)==0x10688 and d[0x10688]==2
print('state byte 0x10688 initial 2. States 1,2 skip inner transition. Other states set 1 then 2 assuming calls return.')
r=Path('extracted/smu/comparison/robin3.body.bin').read_bytes()
for addr in (0x151b0,0x151d0,0x151e0):
 print('older BC',hex(addr),'raw l32r candidates',*[hex(i) for i in range(len(r)-3) if r[i]&15==1 and (t:=((i+3)&~3)+4*(int.from_bytes(r[i+1:i+3],'little')-65536))>=0 and struct.unpack_from('<I',r,t)[0]==addr])
