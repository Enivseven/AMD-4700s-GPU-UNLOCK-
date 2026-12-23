"""Find the boot-code field source separately from the current reading."""
from pathlib import Path
import struct,json
print('build context input7 input27 low_word high_word shift store load updater lower')
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
    d=Path(json.loads(q.read_text())['file']).read_bytes()
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
    def only(op):
        a,=[i for i,v in ops.items() if v==op]
        return a
    def target(i):return int(ops[i].split()[-1],16)
    def lit(i):
        assert ops[i].startswith('l32r')
        return struct.unpack_from('<I',d,target(i))[0]
    store=only('s8i a10, a2, 0x27')
    load=only('l8ui a10, a10, 0x27')
    init=store-(31 if q.stem.startswith('bc') else 25)
    r=target(init+8)
    assert r==target(init+22)
    assert ops[init+14]=='movi.n a11, 0x8'
    ctx=lit(init+11)
    u=target(load+3)
    assert ctx==lit(load-6)==lit(u+3)
    assert ops[u+48]=='s8i a2, a3, 0x24' and ops[u+51]=='ssi f0, a3, 0x20'
    assert ops[r+6]=='movi.n a11, 0xfc' and d[r+6:r+8]==bytes.fromhex('7ccb')
    sel=lit(init+19)
    off=(sel>>3)&~3
    print(q.stem.split('-')[0],*map(hex,[ctx,lit(init+3),sel,lit(r+21)+off,lit(r+3)+off,sel%32,store,load,u,target(u+24)]))
    assert ops[r+0x2d]=='mov.n a10, a6' and ops[r+0x2f]=='mov.n a11, a7'
    assert ops[target(r+0x33)+9]=='src a2, a3, a2'
    assert ops[r+0x38]=='extui a10, a10, 0x0, 0x1'
