"""Re-decode every listed MOVI.N from raw RI7 bits using LLVM Xtensa format."""
import json
from pathlib import Path
print('build pc raw destination listed signed word')
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
    d=Path(json.loads(q.read_text())['file']).read_bytes()
    for line in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]:
        pc,size,op=line.split('\t',2)
        if not op.startswith('movi.n '):continue
        pos=int(pc,16)
        raw=d[pos:pos+2]
        lo,hi=raw
        assert lo&0x8f==12 and size=='2'
        imm=(lo&0x70)|(hi>>4)
        signed=imm-128 if imm>=96 else imm
        dst,shown=op[7:].split(', ')
        assert dst==f'a{hi&15}' and int(shown,0)%256==signed%256
        if signed!=int(shown,0):
            print(q.stem.split('-')[0],pc,raw.hex(),dst,shown,signed,hex(signed&0xffffffff))
