"""Bounded literal-derived scan adapted from restore_field_writers.py."""
import json,re,struct
from pathlib import Path
p=Path("logs/xtensa")
d=Path(json.loads((p/"bc250-smu0587-queues.json").read_text())["file"]).read_bytes()
ctx=struct.unpack_from("<I",d,0x171dc)[0]
rows=(p/"bc250-smu0587-body.instructions.tsv").read_text().splitlines()[1:]
def stores():
    regs={}
    end=None
    for line in rows:
        a,size,s=line.split('\t',2)
        pc=int(a,16)
        op,_,args=s.partition(' ')
        fields=args.split(', ')
        if pc!=end or op=='entry':regs.clear()
        end=pc+int(size)
        store=re.fullmatch(r'(s8i|s16i|s32i|ssi)(\.n)?',op)
        if store and fields[1] in regs:
            value,site=regs[fields[1]]
            addr=value+int(fields[2],0)
            for k in range(0x110,0x2d0,4):
                if addr<ctx+k+4 and ctx+k<addr+{'s8i':1,'s16i':2,'s32i':4,'ssi':4}[store[1]]:
                    yield k,pc,site
        if op=='l32r':
            regs[fields[0]]=(struct.unpack_from('<I',d,int(fields[1],0))[0],pc)
        elif op in ('addi','addi.n','addmi','mov','mov.n') and fields[1] in regs:
            v,site=regs[fields[1]]
            regs[fields[0]]=(v+(int(fields[2],0) if len(fields)==3 else 0),site)
        elif op.startswith('call'):
            if op in ('call8','callx8'):regs={r:v for r,v in regs.items() if int(r[1:])<8}
            else:regs.clear()
        elif op.startswith('ret') or op=='j':regs.clear()
        elif not store and not op.startswith(('b','memw','ssl','ssr')):
            regs.pop(fields[0],None)
expected={int(v[0],16):int(v[3],16) for v in (l.split() for l in (p/'p5-snapshot.txt').read_text().splitlines()[1:])}
ops={int(a,16):op for a,n,op in (l.split('\t') for l in rows)}
for pc,op in [(0x2a6a3,'movi a2, 0x10'),(0x2a6a6,'mov a4, a11'),(0x2a6a9,'loopgtz a2, 0x0002a6ef'),(0x2a6ed,'addi.n a4, a4, 0x4')]:
    assert ops[pc]==op
for first,pc in [(0x110,0x2a6ca),(0x150,0x2a6d9),(0x190,0x2a6ea)]:
    assert ops[pc].endswith(f', a4, {first:#x}')
    for i in range(16):expected[first+i*4]=pc
seen=set()
for k,pc,site in stores():
    if expected.get(k)!=pc:print('additional candidate',hex(k),hex(pc),hex(site),ops[pc])
    else:seen.add(pc)
print('expected sites',len(set(expected.values())),'seen',len(seen),'missing',list(map(hex,set(expected.values())-seen)))
print('expected slots',len(expected),'serialized nonzero',sum(any(d[ctx+i:ctx+i+4]) for i in expected))
print('gap',hex(ctx+0x224),d[ctx+0x224:ctx+0x228].hex())
assert len(expected)==111 and seen==set(expected.values())
print('direct snapshot calls',[hex(a) for a,s in ops.items() if s=='call8 0x0002a68c'])
