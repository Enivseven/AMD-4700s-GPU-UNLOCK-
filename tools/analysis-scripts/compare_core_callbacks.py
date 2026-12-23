"""Compare complete Xtensa leaf routines after resolving literal pool references."""
import json,re,struct,hashlib
from pathlib import Path
builds={}
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
    name=q.stem.removesuffix('-queues')
    data=Path(json.loads(q.read_text())['file']).read_bytes()
    def resolve(m):
        return hex(struct.unpack_from('<I',data,int(m[0],16))[0])
    funcs=builds[name]={}
    start=None
    for line in q.with_name(name+'-body.instructions.tsv').read_text().splitlines()[1:]:
        addr,size,op=line.split('\t',2)
        pc=int(addr,16)
        if op.startswith('entry '):
            start=pc
            end=pc
            body=[]
        if start is None or end!=pc:continue
        end+=int(size)
        body.append(re.sub(r'0x[0-9a-f]+$',resolve,op) if op.startswith('l32r ') else op)
        if op.startswith('retw'):
            funcs[start]='\n'.join(body)
            start=None
print('build\tboard_reference\tentry\tcontext\tnormalized_sha256')
for ref in (0x20c44,0x20c7c):
    template=builds['board-smu046e'][ref].replace('0xcf38','CORE_ARRAY')
    assert '0x14010a8' in template
    for name,funcs in builds.items():
        ctx={'bc250':'0xd098','c0a':'0xcf50'}.get(name.split('-')[0],'0xcf38')
        matches=[hex(a) for a,b in funcs.items() if b.replace(ctx,'CORE_ARRAY')==template]
        print(name,hex(ref),','.join(matches) or 'unresolved',ctx,hashlib.sha256(template.encode()).hexdigest() if matches else '-',sep='\t')
        assert len(matches)==1
        data=Path(json.loads(Path('logs/xtensa',name+'-queues.json').read_text())['file']).read_bytes()
        ptr=struct.pack('<I',int(matches[0],16))
        assert ptr in data
