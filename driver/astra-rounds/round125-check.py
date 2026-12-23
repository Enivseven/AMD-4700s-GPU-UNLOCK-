from pathlib import Path
import sys,re
def verify(s,target=None):
    assert not re.search('partial124|hardware fence pending|page fault|WARNING:|kernel BUG|Oops:|MODE1 reset|stop unconfirmed|Memory manager not clean',s)
    if target is not None:
        m=re.search(r'bound122 begin target=(\d+) seq=(\d+)',s)
        assert m and int(m[1])==target and 'wide=1' in s
        seq=int(m[2])
    else:
        assert 'bound122 compute-only ready' in s and 'MQD se0=0x3ff03ff se1=0x3ff03ff' in s
        assert 'vm119 released' not in s
        seq=1
    masks=[0]*4
    sizes=[32768]*4 if target==41 else [512,2048,8192,32768]
    end_only=target is not None and 42<=target<=81
    if end_only:
        assert s.count('sched119 trial=')==1 and s.count('end125 target=')==1
        assert 'code=0x40000400 output=0x40001000 lanes=32' in s
        sizes=[32]
    for i,n in enumerate(sizes,1):
        def row(kind):
            rows=[l for l in s.splitlines() if f'{kind}119 trial={i} ' in l]
            assert len(rows)==1,rows
            return dict(re.findall(r'(\w+)=(\S+)',rows[0]))
        f=row('sched')
        assert int(f['start'])==seq and f['status']=='1' and 0<int(f['vmid'])<8
        if f['verified']=='1':
            seq+=1
            assert int(f['mapping'])==seq
        seq+=1
        assert int(f['emitted'])==int(f['completed'])==seq
        if end_only:
            assert f'end125 target={target} bit_index={target-42} entry=0x40000400 changed=0 completed={seq} rc=0' in s
            continue
        v=row('shader')
        assert v['valid']==f'{n}/{n}' and int(v['seq'])==seq
        assert all(v[k]=='0' for k in ('wrong','missing','outside','inconsistent','check','guard_changes'))
        for a,x in enumerate(v['masks'].split('/')): masks[a]|=int(x,0)
    assert 'credits=0 rc=0' in s
    if target is not None:assert f'bound122 end target={target} seq={seq} rc=0' in s
    if end_only:
        print('PASS end-only fence',seq,'selection bit',target-42,'placement unknown')
        return
    if target==41:
        assert any(masks) and all(0<=x<1<<20 for x in masks)
        seen=[(a//2,a%2,w) for a,x in enumerate(masks) for w in range(5) if x & (15<<(4*w))]
        print('Observed SE, SA, WGP',len(seen),seen)
    elif target:
        array=(target-1)//10
        wgp=(target-1)%10//2
        assert masks[array] and not masks[array]&~(15<<(wgp*4)) and sum(masks)==masks[array]
    else: assert masks==[5,0,5,0]
    print('PASS target',target,'sums',sum(sizes),'seq',seq,'masks',*[hex(x) for x in masks],flush=True)
if __name__=='__main__':
    verify(Path(sys.argv[1]).read_text(),int(sys.argv[2]) if len(sys.argv)>2 else None)
