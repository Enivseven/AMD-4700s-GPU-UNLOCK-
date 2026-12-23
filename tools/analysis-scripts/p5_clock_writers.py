"""Linear candidate scan, supplemented by explicit alternate-branch checks below."""
import json,struct,re
from pathlib import Path
p=Path('logs/xtensa')
print('build field pc op address source_base_pc')
for q in sorted(p.glob('*-queues.json')):
    name=q.stem.split('-')[0]
    if name!='bc250':continue
    ctx=0x1087c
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
            for k in (0,1,2,3):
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
q=p/'bc250-smu0587-queues.json'
d=Path(json.loads(q.read_text())['file']).read_bytes()
ins={int(a,16):s for a,n,s in (l.split('\t') for l in (p/'bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
def literal(pc):
 return struct.unpack_from('<I',d,int(ins[pc].split(', ')[1],16))[0]
assert literal(0x2af2f)+0x40==literal(0x2af35)+0x1cc==0x13440
assert literal(0x2af55)+0x1a0==literal(0x2b0ca)+0x1a0==literal(0x2b4da)+0x3a0==0x1087c
for pc,s in {0x2af32:'call8 0x0002aa20',0x2aa2e:'ssi f0, a2, 0x40',0x2aa87:'ssi f0, a2, 0x40',0x2aadb:'ssi f0, a2, 0x40',0x2ab0c:'ssi f1, a2, 0x40',0x2af4c:'lsi f0, a2, 0x1cc',0x2af4f:'ssi f0, a1, 0x0',0x2afab:'lsi f8, a1, 0x0',0x2afae:'beqz.n a13, 0x0002afb6',0x2afb0:'ssi f8, a3, 0x1a0',0x2afb3:'j 0x0002afc6',0x2afbb:'movi.n a10, 0x7',0x2afbd:'call8 0x00023c40',0x2afc0:'wfr f9, a10',0x2afc3:'ssi f9, a3, 0x1a0',0x2b0d0:'const.sf f0, 0x0',0x2b0e2:'ssi f0, a8, 0x1a0'}.items():assert ins[pc]==s,(pc,ins[pc])
print('0x13440 helper output -> 0x1087c via 0x2afb0 or conversion via 0x2afc3')
addr=literal(0x23c48)+72*7+16
print('selector 7 coefficient',hex(addr),struct.unpack_from('<f',d,addr)[0])
