"""Offline cross-check of queue metadata, getter sources and saved traffic."""
import json,struct
from pathlib import Path
p=Path('logs/xtensa')
print('build set clear cpu_get gfx_get raw_gfx_slot context scale last_q0')
for q in sorted(p.glob('*-queues.json')):
    j=json.loads(q.read_text())
    d=Path(j['file']).read_bytes()
    queues={t['queue_id']:{e['message_id']:e for e in t['entries']} for t in j['queues']}
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
    def raw(i,fmt='<I'):return struct.unpack_from(fmt,d,i)[0]
    def lit(i,fmt='<I'):return raw(int(ops[i].split()[-1],16),fmt)
    s,c,a,b=[queues[3][k]['handler'] or 0 for k in (15,16,54,55)]
    ctx=lit(a+6)
    for entry,off in [(a,0),(b,32)]:
        if not entry:continue
        assert ops[entry+12]==f'lsi f1, a8, {hex(off)}'
        assert lit(entry+6)==ctx and lit(entry+3,'<f')==lit(a+3,'<f')
    if not b:
        for i,k in [(s,28),(c,25)]:assert ops[i+k]==f'beqi a9, 0x1, 0x{i+k-9:08x}'
    else:
        assert ops[s+28]==ops[queues[0][59]['handler']+8]=='call8 0x0002bda4'
    pos=queues[3][55]['entry_offset']
    print(q.stem.split('-')[0],*map(hex,[s,c,a,b]),d[pos:pos+8].hex(),hex(ctx),lit(a+3,'<f'),hex(max(queues[0])))
print('C03 capture',sorted(set((j['queue'],j['command_hex'])for j in map(json.loads,open('logs/ssd-evidence/combined-c03-gate-run.jsonl')) if 'command_hex'in j)))
