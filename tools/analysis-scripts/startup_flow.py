"""Follow individual literal values along local branches, bounded by address range."""
import re,struct
def accesses(before,ops,d,resolved,wide=False):
    work=[]
    ceiling=0x4000000 if wide else 0x1200000
    hits=set()
    seen=set()
    for pc in before:
        n,s=ops[pc]
        if s.startswith('l32r '):
            r,v=s[5:].split(', ')
            addr=struct.unpack_from('<I',d,int(v,16))[0]
            if 0x1000000<=addr<ceiling:work.append((pc+n,r,addr))
    while work:
        pc,r,v=work.pop()
        if pc not in before or (pc,r,v) in seen:continue
        seen.add((pc,r,v))
        n,s=ops[pc]
        op,_,tail=s.partition(' ')
        fields=tail.split(', ')
        if op.startswith(('ret','break','entry')):continue
        if op.startswith('call'):
            if op not in ('call8','callx8') or int(r[1:])>=8 or s=='call8 0x00001b78':continue
            work.append((pc+n,r,v))
            continue
        if op=='jx':
            work.extend((dest,r,v) for dest in resolved.get(pc,()))
            continue
        if op=='j' or op.startswith(('b','loop')):
            work.extend((int(t,16),r,v) for t in fields if re.fullmatch('0x[0-9a-f]{8}',t))
            if op!='j':work.append((pc+n,r,v))
            continue
        mem=re.fullmatch(r'([ls](?:8ui|8i|16ui|16si|16i|32i|si))(?:\.n)?',op)
        if mem and fields[1]==r:
            addr=v+int(fields[2],0)
            if wide or 0x1100000<=addr<0x1160000 or 0x100b000<=addr<0x100b040:
                hits.add((pc,addr,s))
        if op in ('addi','addi.n','addmi','mov','mov.n') and fields[1]==r:
            new=v+(int(fields[2],0) if len(fields)==3 else 0)
            if abs(new-v)<=0x10000 and 0x1000000<=new<ceiling:work.append((pc+n,fields[0],new))
        if fields[0]!=r or (mem and op.startswith('s')) or op.startswith(('wsr','ssl','ssr')):
            work.append((pc+n,r,v))
    return sorted(hits)
