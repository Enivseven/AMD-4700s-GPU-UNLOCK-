from pathlib import Path
import re,sys
raw=[0,1,2,8,9,16,17,18,24,25]
def verify(s,t):
    assert not re.search(r'hardware fence pending|page fault|WARNING:|kernel BUG|Oops:|MODE1 reset|stop unconfirmed|rc=-|partial124',s)
    (start,),=[(int(x),) for x in re.findall(fr'bound122 begin target={t} seq=(\d+) wide=1',s)]
    if 910<=t<=913:
        pg=0x800000+8*((t-910)&1)
        spi=31 if (t-910)&2 else 65535
        assert f'wake132 mode={t} pg={pg:#x} lb=0x1f max=0x14 rc=0' in s
        assert all(f'wake132 bank={i} cc=0xffe00000 spi={spi:#x} aon=0x1f' in s for i in range(4))
        assert f'bound122 end target={t} seq={start} rc=0' in s
        print('Wake readbacks verified',t)
        return
    assert 1<=t<=40 or t in (304,308,312,316,320)
    ramp=t>=304
    width=(t-300)//4
    idx=(t-1)//2
    if not ramp:assert s.count(f"select133 target={t} se={idx//10} mask={1<<((t-1)%20):#x}\n")==4
    allowed=sum(1<<n for n in set(raw[:width]+raw[5:5+width])) if ramp else 1<<raw[idx%10]
    bits=(0x155 & ((1<<(2*width))-1))*0x401 if ramp else 0
    seq=start
    total=0
    seen=[0,0]
    for i,n in enumerate([128,256,512,1024] if ramp else [512,2048,8192,32768],1):
        def row(key):
            line,=[l for l in s.splitlines() if key in l]
            return dict(re.findall(r'(\w+)=(\S+)',line))
        f=row(f'sched119 trial={i} ')
        assert int(f['start'])==seq and f['status']=='1' and 0<int(f['vmid'])<8
        if f['verified']=='1':
            seq+=1
            assert int(f['mapping'])==seq
        seq+=1
        assert int(f['emitted'])==int(f['completed'])==seq
        v=row(f'shader119 trial={i} ')
        assert v['valid']==f'{n}/{n}' and int(v['seq'])==seq
        assert all(v[k]=='0' for k in ('wrong','missing','outside','inconsistent','check','guard_changes'))
        for j,k in ((0,'first'),(n-1,'last')):
            assert int(v[k],0)==(((0x9e3779b9*(j+1))^i)+0x7f4a7c15*(j^0x1357)+i-1)&0xffffffff
        ids=row(f'raw132 target={t} trial={i} ')
        m=[int(ids['se'+str(e)],0) for e in range(2)]
        assert any(m) and not ((m[0]|m[1])&~allowed)
        if not ramp:assert m[idx//10]==allowed and m[1-idx//10]==0
        else:assert f'ramp132 target={t} groups={n//32} per_se={bits:#x} allowed={allowed:#x}' in s
        for e in range(2):seen[e]|=m[e]
        total+=n
    assert f'bound122 end target={t} seq={seq} rc=0' in s and 'credits=0 rc=0' in s
    print('PASS',t,'sums',total,'raw SE masks',*map(hex,seen),'distinct codes',sum(x.bit_count() for x in seen))
if __name__=='__main__':verify(Path(sys.argv[1]).read_text(),int(sys.argv[2]))
