"""Linear local address propagation for candidate writes to restore fields."""
import json,struct,re
from pathlib import Path
p=Path('logs/xtensa')
contexts={r[0]:int(r[1],16) for r in (s.split() for s in (p/'restore-code-source.txt').read_text().splitlines()[1:])}
print('build field pc op address source_base_pc')
for q in sorted(p.glob('*-queues.json')):
    name=q.stem.split('-')[0]
    ctx=contexts[name]
    d=Path(json.loads(q.read_text())['file']).read_bytes()
    regs={}
    end=None
    for line in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:]:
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
            for k in (0x20,0x24,0x25,0x26,0x27,0x64,0x65):
                if addr<=ctx+k<addr+{'s8i':1,'s16i':2,'s32i':4,'ssi':4}[store[1]]:
                    print(name,hex(k),hex(pc),op,hex(addr),hex(site))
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
