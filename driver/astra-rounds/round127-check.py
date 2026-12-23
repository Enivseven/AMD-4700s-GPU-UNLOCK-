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
    single=target is not None and 42<=target<=241
    if single:
        assert s.count('sched119 trial=')==1 and s.count('wave126 target=')==1
        kind,pos=divmod(target-42,40)
        entry=0x40000400+kind*256
        assert f'code={entry:#x} output=0x40001000 lanes=32' in s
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
        if single:
            line=next(l for l in s.splitlines() if 'wave126 target=' in l)
            w={k:int(v,0) for k,v in re.findall(r'(\w+)=(\S+)',line)}
            pairs=[0,0,1,0,32][kind]
            assert (w['target'],w['variant'],w['bit_index'],w['entry'])==(target,kind,pos,entry)
            assert w['completed']==seq and w['pairs']==pairs
            assert all(w[k]==0 for k in ('wrong','outside','guard_changes','rc'))
            if pairs:
                h=w['id']
                assert h & ~0xd3f1f==0
                assert (h>>18&3,h>>16&1,h>>10&15,h>>8&3)==(w['se'],w['sa'],w['wgp'],w['simd'])
                assert (w['se'],w['sa'],w['wgp'])==(pos//20,pos//10%2,pos%10//2)
                assert w['value']==(0x12600011 if kind==2 else 0x12500000)
            else:
                assert w['value']==0xcafedead
            continue
        v=row('shader')
        assert v['valid']==f'{n}/{n}' and int(v['seq'])==seq
        assert all(v[k]=='0' for k in ('wrong','missing','outside','inconsistent','check','guard_changes'))
        for a,x in enumerate(v['masks'].split('/')): masks[a]|=int(x,0)
    assert 'credits=0 rc=0' in s
    if target is not None:assert f'bound122 end target={target} seq={seq} rc=0' in s
    if single:
        print('PASS variant',kind,'fence',seq,'selection bit',pos,'HW ID',hex(w['id']) if pairs else 'unknown',flush=True)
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
