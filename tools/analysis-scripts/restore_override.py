"""Check static override reachability. No hardware I/O."""
import json,struct
from pathlib import Path
p=Path('logs/xtensa')
print('build override calls pointer_offset gate26 gate64 cached65 ack_branches')
for q in sorted(p.glob('*-queues.json')):
    d=Path(json.loads(q.read_text())['file']).read_bytes()
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
    store,=[a for a,s in ops.items() if s=='s8i a2, a3, 0x65']
    entry=store-22
    assert ops[entry]=='entry a1, 0x20'
    ctx=struct.unpack_from('<I',d,int(ops[entry+9].split()[-1],16))[0]
    assert ops[store-6]=='s8i a8, a3, 0x26' and ops[store+8]=='s8i a9, a3, 0x26'
    calls=[hex(a) for a,s in ops.items() if s==f'call8 0x{entry:08x}']
    ptr=d.find(struct.pack('<I',entry))
    branches=[]
    for a,s in ops.items():
        if s.startswith('beqi a9, 0x1,') and ops.get(a-12,'').startswith('call8') and ops.get(a-5)=='call8 0x00000fa8' and int(s.split()[-1],16)==a-9:
            branches.append(hex(a))
    assert len(branches)==(0 if q.stem.startswith("bc") else 2)
    for branch in branches:
        assert ops[int(branch,16)-7]=="movi.n a11, 0x1"
    print(q.stem.split('-')[0],hex(entry),','.join(calls) or '-',hex(ptr) if ptr>=0 else '-',*(d[ctx+k] for k in (38,100,101)),','.join(branches))
