from pathlib import Path
import re,sys
def chain(prev,s):
    start,=re.findall(r'bound122 begin target=0 seq=(\d+)',s)
    end,=re.findall(r'bound122 end target=0 seq=(\d+) rc=0',s)
    assert int(start)==prev and int(end)>prev
    return int(end)
if __name__=='__main__':
    n=int(sys.argv[1])
    assert 1<=n<=24
    runs=re.findall(r'sched119 trial=4 .*?completed=(\d+)',Path('round130-run.log').read_text())
    assert len(runs)==1
    prev=int(runs[0])
    for i in range(1,n+1):
        prev=chain(prev,Path(f'round130-batch-{i}.log').read_text())
    print('continuous through fence',prev,'repeat sums',n*43520)
