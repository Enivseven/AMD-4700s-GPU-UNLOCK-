import json,struct,re,csv
from pathlib import Path
root=Path('logs/xtensa')
rows=list(csv.DictReader((root/'core-callbacks.tsv').open(),delimiter='\t'))
print('build compare input_A multiplier_A offset_A input_B multiplier_B runtime_float first_if_less first_otherwise')
patterns=set()
for q in sorted(root.glob('*-queues.json')):
    name=q.stem.removesuffix('-queues')
    d=Path(json.loads(q.read_text())['file']).read_bytes()
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in q.with_name(name+'-body.instructions.tsv').read_text().splitlines()[1:])}
    x,y=[int(r['entry'],16) for r in rows if r['build']==name]
    base=y+0x3c
    def lit(p):
        assert ops[p].startswith('l32r ')
        return struct.unpack_from('<I',d,int(ops[p].split()[-1],16))[0]
    def real(p):return struct.unpack('<f',struct.pack('<I',lit(p)))[0]
    def call(p):return int(ops[p].split()[-1],16)
    convert=call(base+0x2a)
    assert call(base+0x7f)==base+0x96 and call(base+0x92)==base+0xa6
    assert lit(base+0x79)==x and lit(base+0x6d)==y
    assert call(base+0x16)==call(base+0x38)
    def norm(a,b):
        return tuple(re.sub('0x[0-9a-f]{8}$','@',op) for p,op in ops.items() if a<=p<b)
    patterns.add((norm(base,base+0xa6),norm(convert,convert+0x1d)))
    print(name,hex(base+0x76),hex(lit(base+0x13)),real(convert+3),real(convert+9),hex(lit(base+0x35)),real(base+0x3b),hex(lit(base+0x5f)+12),hex(x),hex(y))
assert len(patterns)==1
