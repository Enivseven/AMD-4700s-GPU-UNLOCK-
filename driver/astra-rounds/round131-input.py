from pathlib import Path
import re,sys
def verify_vectors(s):
    boot='bound122 compute-only ready' in s
    phases=re.findall(r'power131 phase=(\w+) target=0 ',s)
    assert phases==(['before_rlc','after_rlc'] if boot else [])+['pre','post']*4,phases
    (start,salt),=re.findall(r'input131 target=0 start=(\d+) salt=(\w+)',s)
    assert int(start)==int(re.search(r'sched119 trial=1 start=(\d+)',s)[1])
    salt=int(salt,0)
    assert salt==int(start)*0x9e3779b9 & 0xffffffff
    rows=re.findall(r'shader119 trial=(\d+) valid=\d+/(\d+) .*?first=(\w+) last=(\w+)',s)
    assert len(rows)==4
    for t,n,a,b in rows:
        t=int(t)
        for i,v in ((0,a),(int(n)-1,b)):
            expected=((0x9e3779b9*(i+1))^t)+salt+0x7f4a7c15*(i^0x1357)+t-1
            assert int(v,0)==expected&0xffffffff
    print('Verified input salt and endpoints',hex(salt))
if __name__=='__main__':verify_vectors(Path(sys.argv[1]).read_text())
