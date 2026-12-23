"""Little-endian Xtensa direct call/jump and absolute pointer scan at every byte."""
from pathlib import Path
import json,csv,struct
p=Path('logs/xtensa')
print('build target calls jumps pointers cache1 cache2 enable')
for row in csv.DictReader((p/'bit2-settings-references.tsv').open(),delimiter='\t'):
    b=row['build']
    target=int(row['settings_entry'],16)
    d=Path(json.loads((p/(b+'-queues.json')).read_text())['file']).read_bytes()
    ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in (p/(b+'-body.instructions.tsv')).read_text().splitlines()[1:])}
    assert ops[target].startswith('entry ')
    lit=int(ops[target+3].split()[-1],16)
    ctx=struct.unpack_from('<I',d,lit)[0]
    calls=[];jumps=[];ptr=[]
    for i in range(len(d)-2):
        if d[i]&15==5 or d[i]&63==6:
            u=int.from_bytes(d[i:i+3],'little')>>6
            rel=(u^0x20000)-0x20000
            if d[i]&15==5 and (i&~3)+4+rel*4==target:calls.append((i,(d[i]>>4&3)*4))
            if d[i]&63==6 and i+4+rel==target:jumps.append(i)
    for i,typ in calls:
        if i in ops:assert ops[i]==f'call{typ} 0x{target:08x}'
    ptr=d.find(struct.pack('<I',target))
    print(b,hex(target),','.join(f'{hex(i)}/call{t}' for i,t in calls) or '-',','.join(map(hex,jumps)) or '-',hex(ptr) if ptr>=0 else '-',*(struct.unpack_from('<H',d,ctx+k)[0] for k in (20,4)),d[ctx])
    if b.startswith('bc250'):
        wrapper=0x2b13c
        assert struct.pack('<I',wrapper) not in d
        for i in range(len(d)-2):
            v=int.from_bytes(d[i:i+3],'little')
            rel=((v>>6)^0x20000)-0x20000
            assert not (v&15==5 and (i&~3)+4+rel*4==wrapper)
            assert not (v&63==6 and i+4+rel==wrapper)
        assert ops[0x2a1d2]=='call8 0x0002bf1c' and ops[0x2b13a]=='retw.n'
