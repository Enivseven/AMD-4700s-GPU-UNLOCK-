"""Offline cross-check of C03 queue 3 message 27. Run from project root."""
import json, struct
from pathlib import Path
p = Path('logs/xtensa')
rom = Path(json.loads((p/'c03-smu046d-queues.json').read_text())['file']).read_bytes()
def word(i):
    return struct.unpack_from('<I', rom, i)[0]
ins = {}
for row in (p/'c03-smu046d-body.instructions.tsv').read_text().splitlines():
    a,n,s = row.split('\t',2)
    if a.startswith('0'):
        ins[int(a,16)] = int(n),s
base = word(0xb88)+0x1fc
for q in (3,4):
    d = word(base+4*q)+8*27
    print(f'Q{q} descriptor {d:#x} handler {word(d):#x} flags {rom[d+5]:#x} response pointer {word(word(0xba0)+12*q+16):#x}')
    assert word(d)==0x27f2c and not rom[d+5]&128
for a,s in [(0xf4b,'mov.n a12, a2'),(0xf4d,'call8 0x000026b4'),(0x2709,'s32i.n a4, a7, 0x4'),(0x270b,'s32i.n a2, a7, 0x0'),(0x27f2f,'bnei a2, 0x3, 0x00027f35'),(0x27f32,'call8 0x00027e2c'),(0x27f37,'movi.n a11, 0x1'),(0x27f39,'call8 0x00000fa8'),(0x27f05,'movi.n a10, 0x2'),(0x27f07,'call8 0x00027cfc'),(0x27d02,'s8i a2, a3, 0x2')]:
    assert ins[a][1]==s,hex(a)
a=0x27ed3
while a<0x27f2a:
    n,s=ins[a]
    assert not s.startswith(('b','j','ret','loop')),s
    a+=n
assert a==0x27f2a and ins[a][1]=='retw.n'
print(f'Full path passes 2 to byte setter at destination {word(0x17194)+2:#x} if helpers return normally')
for line in Path('logs/ssd-evidence/combined-c03-gate-run.jsonl').read_text().splitlines():
    event=json.loads(line)
    if event.get('queue')==3:
        print(event)
# Archived query() emits issuing_once only after verifying response == 0.
from hashlib import sha256
capture = Path('logs/ssd-evidence/combined-c03-gate-run.jsonl').read_bytes()
assert sha256(capture).hexdigest() == '08e9e188c85afb7e91d3ae99624d0cdc9fb137cedd821a39f210c18a23ad82eb'
events = list(map(json.loads, capture.splitlines()))
for queue,command,arg,reply in [(0,2,0,0x460d00),(3,27,3,3)]:
    pre,issue,result = [e for e in events if e.get('queue') == queue]
    assert [e['event'] for e in (pre,issue,result)] == ['mailbox_pre','issuing_once','mailbox_reply']
    assert pre['old_cmd_arg_status'][2]=='0x1' and pre['command_hex']==issue['message']==hex(command)
    assert issue['argument']==arg and result['argument']==hex(reply) and result['status']=='0x1'
    print(f'Q{queue} idle 1 -> verified zero inferred from archived query() -> reply 1')
# Follow the Xtensa windowed call8 first argument from dispatcher to worker.
for a,s in {
 0xe5f:'movi.n a10, 0x3',0xe61:'call8 0x00000ebc',
 0x27fb:'l32r a10, 0x00000d28',0x2804:'addi a11, a10, -0x44',
 0x280a:'addx2 a9, a6, a6',0x280d:'addx4 a9, a9, a11',
 0x2816:'l32i.n a4, a9, 0x0',0x281e:'s32i.n a4, a2, 0x0',
 0x282c:'l32i.n a5, a9, 0x4',0x2839:'s32i.n a5, a2, 0x4',
 0x1e7b:'mov.n a10, a1',0x1e7d:'call8 0x00001fc4',
 0x1fd0:'mov.n a10, a2',0x1fd5:'call8 0x000027f8',
 0x1e86:'l32i.n a10, a1, 0x4',0x1e88:'l32i.n a12, a1, 0x0',
 0x1e90:'callx8 a12',0x1e96:'callx8 a12'}.items():
    assert ins[a][1]==s,hex(a)
ranges=[(0xe5c,0xfbc),(0x1e78,0x1e9f),(0x1fc4,0x2040),(0x26b4,0x287e)]
for f in sorted(p.glob('*-queues.json')):
    body=Path(json.loads(f.read_text())['file']).read_bytes()
    def u(i):
        return struct.unpack_from('<I',body,i)[0]
    assert all(body[i:j]==rom[i:j] for i,j in ranges)
    assert u(0xd28)-0x44==u(0xcb0) and u(0xccc)==0x1e78
    table=u(0xb88)+0x1fc
    d=u(table+12)+27*8
    h=u(d)
    listing=(p/f.name.replace('-queues.json','-body.instructions.tsv')).read_text()
    branch=next((x for x in listing.splitlines() if x.startswith(f'{h+3:08x}\t')), 'unknown')
    print(f'{f.stem} shared code pool={u(0xcb0):#x} Q3=Q4:{u(table+12)==u(table+16)} handler={h:#x} flags={body[d+5]:#x}',branch)
