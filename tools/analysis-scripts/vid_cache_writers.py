"""Linear candidate scan for voltage-related cache fields, followed by literal verification."""
import json,struct,re
from pathlib import Path
p=Path('logs/xtensa')
contexts={l.split()[0]:int(l.split()[6],16) for l in (p/"voltage-dispatch.txt").read_text().splitlines()[1:7]}
targets={}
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
            for k in (0,0x20,0x24):
                if addr<=ctx+k<addr+{'s8i':1,'s16i':2,'s32i':4,'ssi':4}[store[1]]:
                    print(name,hex(k),hex(pc),op,hex(addr),hex(site))
                    if k==0x20:targets[name]=pc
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
assert len(targets)==6
for name,pc in targets.items():
 q,=p.glob(name+'*-queues.json')
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 ops={int(a,16):s for a,n,s in (l.split('\t') for l in q.with_name(q.stem.replace('-queues','-body.instructions.tsv')).read_text().splitlines()[1:])}
 def const(at):
  assert ops[at].startswith('l32r')
  return struct.unpack_from('<f',d,int(ops[at].split(', ')[1],0))[0]
 assert [ops[i] for i in range(pc-18,pc+1,3)]==['ufloat.s f3, a2, 0x0','wfr f4, a11','mul.s f1, f3, f4','wfr f2, a10','add.s f0, f1, f2','s8i a2, a3, 0x24','ssi f0, a3, 0x20']
 slope,bias=const(pc-24),const(pc-21)
 assert abs(slope+1/160)<1e-8 and abs(bias-1.55)<1e-7
 print(name,hex(pc),'VID slope',slope,'bias',bias)
