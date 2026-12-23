"""Verify direct calls and state transition branches in the 4800S SMU."""
from pathlib import Path
import struct
d=Path('extracted/smu/comparison/prox4800.body.bin').read_bytes()
ops={}
for tag in ('states','events'):
 for line in Path('logs/xtensa/prox4800-'+tag+'.instructions.tsv').read_text().splitlines()[1:]:
  a,n,s=line.split('\t');ops[int(a,16)]=s
def word(a):return struct.unpack_from('<I',d,a)[0]
def call(a):
 x=int.from_bytes(d[a:a+3],'little')
 assert x&63==37
 return (a&~3)+4+4*((x>>6)^0x20000)-0x80000
for fn in [0x27f80,0x27f8c,0x280b4,0x27a48,0x28250,0x28280]:
 sites=[a for a in range(len(d)-2) if d[a]&63==37 and call(a)==fn]
 print('raw call8',hex(fn),*[hex(a) for a in sites])
 if fn==0x27f80:assert sites==[0x27fb5,0x28071,0x280ec,0x2819f]
for pc,s in {0x27fa3:'l8ui a9, a2, 0x0',0x27faa:'beqz a9, 0x000280a9',0x27fad:'addi a10, a9, -0x3',0x27fb0:'beqz a10, 0x000280a9',0x27fb3:'movi.n a10, 0x3',0x2806a:'movi.n a10, 0x0',0x280ea:'movi.n a10, 0x1',0x2819d:'movi.n a10, 0x2',0x22b7f:'call8 0x00028230',0x22b82:'beqz.n a10, 0x00022b93',0x22b8a:'call8 0x000280b4',0x281dc:'movi.n a11, 0x1'}.items():assert ops[pc]==s
for a,t in [(0x7110,0x27f8c),(0x7118,0x280b4)]:
 pc=word(a)
 assert word(a+4)==6 and call(pc+3)==t and call(pc+10)==0xf1c
 assert d[pc:pc+3]==d[0x281d4:0x281d7] and d[pc+6:pc+10]==d[0x281da:0x281de] and d[pc+13:pc+15]==bytes.fromhex('1df0')
 print('entry',hex(a),'wrapper',hex(pc),'transition',hex(t),'reply 1')
for state in range(4):
 print(state,'via 27f8c',[] if state in [0,3] else [3,0],'via 280b4',[] if state in [1,2] else [1,2])
print('nearby paired save/restore addresses',*[hex(word(0x14594)+512+(word(word(0x150ec)+0x34+8*i)&word(0x14598))) for i in range(13)])
