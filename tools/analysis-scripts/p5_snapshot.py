"""Track register copies in the straight-line tails of P5 save and restore."""
import json,struct
from pathlib import Path
p=Path('logs/xtensa/bc250-smu0587')
d=Path(json.loads(Path(str(p)+'-queues.json').read_text())['file']).read_bytes()
ops={int(a,16):op for a,s,op in (l.split('\t',2) for l in Path(str(p)+'-body.instructions.tsv').read_text().splitlines()[1:])}
word=lambda a:struct.unpack_from('<I',d,a)[0]
ctx=word(0x171dc)
def trace(start,end,save):
    regs={'a6':word(0x17550),'a7':word(0x17550),'a11':ctx}
    result={}
    for pc,op in ops.items():
        if not start<=pc<end or op=='memw' or pc in [0x2a452,0x2a701]:continue
        code,args=op.split(' ',1)
        dst,*src=args.split(', ')
        if code=='l32r':regs[dst]=word(int(src[0],16));continue
        addr=regs[src[0]]+int(src[1],16)
        if code.startswith('l32i'):regs[dst]=(addr,pc)
        else:
            assert code.startswith('s32i')
            origin,load=regs[dst]
            slot,hw=(addr,origin) if save else (origin,addr)
            assert slot not in result and ctx<=slot<ctx+0x400
            result[slot]=(hw,load,pc)
    return result
s=trace(0x2a6ef,0x2a936,True)
r=trace(0x2a440,0x2a68a,False)
print('offset saved_hw read_pc save_pc restored_hw load_pc write_pc stored_value')
for k in sorted(s.keys()|r.keys()):
    print(hex(k-ctx),*(hex(x) if x!=None else '-' for x in (*s.get(k,[None]*3),*r.get(k,[None]*3),word(k))))
assert s.keys()==r.keys() and len(s)==len({v[0] for v in s.values()})==63
assert all(s[k][0]==r[k][0] and word(k)==0 for k in s)
