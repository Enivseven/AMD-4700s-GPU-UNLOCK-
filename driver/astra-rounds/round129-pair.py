import re,sys,itertools
from pathlib import Path
def check(s,t):
    assert 42<=t<=241
    p=(t-42)%40
    se,rem=divmod(p,20)
    sa,lane=divmod(rem,10)
    mask=3<<(16*sa+2*(lane//2))
    hits=re.findall(r'pair129 target=(\d+) se=(\d+) mask=(\w+)',s)
    assert hits==[(str(t),str(se),hex(mask))],hits
    views=re.findall(r'spi129 trial=(\d+) se=(\d+) sa=(\d+) cc=(\w+) user=(\w+) reserve=(\S+) count1=(\w+)',s)
    assert len(views)==8 and {tuple(map(int,v[:3])) for v in views}==set(itertools.product(range(2),repeat=3))
    for tr,e,a,c,u,r,n in views:
        if (int(e),int(a))==(se,sa):
            assert not ((int(c,0)|int(u,0)) & (1<<(16+lane//2)))
            print('requested pair',hex(mask),'trial',tr,'reserve',r,'count1',n)
if __name__=='__main__':check(Path(sys.argv[1]).read_text(),int(sys.argv[2]))
