"""Linear candidate scan, bounded by local register lifetime. No path feasibility claim."""
import sys
window=int(sys.argv[1],0) if len(sys.argv)>1 else 0x100b000
span=int(sys.argv[2],0) if len(sys.argv)>2 else 0x400
from pathlib import Path
import struct,json,re
print('build address op site literal_load pool')
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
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
        if re.fullmatch('[sl](8ui|8i|16ui|16si|16i|32i)([.]n)?',op) and fields[1] in regs:
            value,site,pool=regs[fields[1]]
            addr=value+int(fields[2],0)
            if window<=addr<window+span:
                print(q.stem.split('-')[0],hex(addr),op,hex(pc),hex(site),hex(pool))
        if op=='l32r':
            pool=int(fields[1],0)
            regs[fields[0]]=(struct.unpack_from('<I',d,pool)[0],pc,pool)
        elif op.startswith('call'):
            if op in ('call8','callx8'):regs={r:v for r,v in regs.items() if int(r[1:])<8}
            else:regs.clear()
        elif op.startswith('ret') or op=='j':regs.clear()
        elif not op.startswith(('b','s32i','s8i','s16i','memw','ssl','ssr')):
            regs.pop(fields[0],None)
