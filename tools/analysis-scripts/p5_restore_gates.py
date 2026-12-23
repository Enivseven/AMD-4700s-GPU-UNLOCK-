"""Static fallthrough analysis for P5, assuming helpers return normally."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
d=Path(json.loads((p/'bc250-smu0587-queues.json').read_text())['file']).read_bytes()
w=lambda a:struct.unpack_from('<I',d,a)[0]
ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in (p/'bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
for pc,op in {
0x2a2a4:'movi.n a10, 0x2',0x2a2a6:'call8 0x0002a038',0x2a2b1:'call8 0x0002cef4',0x2a2b4:'call8 0x0002b0f4',
0x2cefd:'call8 0x0002aa00',0x2cf00:'beqz.n a10, 0x0002cf0a',0x2cf08:'retw.n',
0x2aa03:'movi.n a10, 0xd',0x2aa05:'call8 0x0002a018',0x2aa16:'addi a2, a2, -0x2',
0x2a01b:'l32r a3, 0x000170a4',0x2a029:'l32i a3, a3, 0x2e8',
0x2b0f7:'movi.n a10, 0x6',0x2b0f9:'call8 0x0001dd34',0x2b0fc:'beqz.n a10, 0x0002b13a',
0x1dd37:'l32r a8, 0x0001739c',0x1dd40:'l32i.n a3, a3, 0x8',0x2b13a:'retw.n'
}.items():assert ops[pc]==op,(hex(pc),ops[pc])
print('CAC guard',hex(w(0x170a4)+0x2e8),'bit 13')
print('next helper guard',hex(w(0x1739c)+8),'bit 6')
print('state bit13 bit6 CAC_body next_helper_body')
for state in range(4):
    for b in range(2):
        for f in range(2):print(state,b,f,int(state==2 and b==0),f)
