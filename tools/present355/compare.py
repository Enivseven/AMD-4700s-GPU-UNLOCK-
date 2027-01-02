"""Offline comparison of two paired BC-250 logs and a six-frame target log."""
from pathlib import Path
import re,sys

def require(cond):
    if not cond: raise ValueError('inconsistent presentation evidence')

def read(text):
    lines=iter(text.splitlines())
    moves={1:119,3:97,5:0,7:32,8:100,40:115,72:97,100:119}
    runs=[]
    for run in (1,2):
        require(next(lines)==f'START {run}')
        seq=[]
        for i in range(120):
            if i in moves: require(next(lines)==f'MOVE {i} {moves[i]}')
            row=next(lines).split()
            require(len(row)==8 and row[:2]==['FRAME',str(i)])
            require(0<int(row[7])<=int(row[2])<100 and int(row[3])>=int(row[2]))
            require(all(re.fullmatch('[a-f0-9]{64}',s) for s in row[4:6]))
            require(0<=int(row[6])<20)
            seq.append(row)
        require(next(lines)=='PASS 120' and len({r[5] for r in seq})==120)
        runs.append(seq)
    require(not list(lines))
    return runs

def verify(before,after,local):
    runs=read(before)+read(after)
    for run in runs[1:]:
        require([r[:6]+r[7:] for r in run]==[r[:6]+r[7:] for r in runs[0]])
    rows=local.splitlines()
    require('SDL Vulkan 1002:13fd' in rows and 'PASS 6 wa' in rows)
    require([x for x in rows if x.startswith('VISIBLE ')]==[f'VISIBLE {i} 0' for i in range(6)])
    for i,line in zip(range(6),[x for x in rows if x.startswith('FRAME ')],strict=True):
        t=line.split()
        require(t[:3]==runs[0][i][:3] and t[3]==runs[0][i][5])
    return [sum(int(r[6]) for r in run) for run in runs]

if __name__=='__main__':
    args=[Path(s).read_text() for s in sys.argv[1:]]
    print('Retries per run',verify(*args))
    for i,k in ((0,'MOVE 7'),(1,'FRAME 20 '),(1,'PASS 120'),(2,'VISIBLE 5 0'),(2,'1002:13fd')):
        bad=args.copy()
        bad[i]=bad[i].replace(k,'missing',1)
        try:verify(*bad)
        except (ValueError,StopIteration):continue
        raise AssertionError('modified record accepted')
    print('Rejected five modified logs')
