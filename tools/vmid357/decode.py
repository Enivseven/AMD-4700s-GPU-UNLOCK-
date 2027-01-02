"""Decode one prime_ib357 line from stdin without accessing a device."""
import re
import sys

def decode(line):
    m=re.fullmatch(r'v=1 frozen=([01]) irq=([0-9]+) status=(0|0x[0-9a-f]{1,8}) gfx=([0-9,]+) compute=([0-9,]+)\n?',line)
    if not m:
        raise ValueError('bad snapshot format')
    frozen,irq,raw,gfx,comp=m.groups()
    irq=int(irq)
    status=int(raw,0)
    if irq>15 or (frozen=='1') != bool(irq) or (not irq and status):
        raise ValueError('inconsistent IRQ state')
    sid=(status>>20)&15 if status not in (0,0xffffffff) else None
    result=[f'first IRQ id={irq} status id={sid} more={status&1 if sid is not None else None}' if irq else 'live sample']
    for name,row in [('gfx',gfx),('compute',comp)]:
        fields=list(map(int,row.split(',')))
        n,vm,want,seen,mask,seq,has,stage,sampled,processed=fields
        if n>=2**64 or max(fields[1:])>=2**32 or vm>15 or mask>65535 or has>1 or sampled>1 or (not has and stage):
            raise ValueError('invalid ring fields')
        if not n:
            if any(fields[1:8]):
                raise ValueError('unexpected precommit data')
            result.append(name+' no user precommit')
            continue
        if not want or bool(mask)!=bool(seen) or mask.bit_count()>seen:
            raise ValueError('invalid IB summary')
        encoding='incomplete' if seen!=want else ('consistent' if mask==1<<vm else 'different')
        progress='unsampled'
        if sampled:
            progress='target' if processed==seq else ('vm stage' if has and stage==processed else 'other')
        result.append(f'{name} intended={vm} encoded_mask={mask:#x} count={seen}/{want} controls={encoding} last_progress={progress}')
    return result

if __name__=='__main__':
    print(*decode(sys.stdin.read()),sep='\n')
