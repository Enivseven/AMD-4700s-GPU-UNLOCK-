from pathlib import Path
import re
s=Path(__file__).with_name('round120-run.log').read_text()
assert not re.search('page fault|kernel BUG|Oops:|WARNING:|MODE1 reset|stop unconfirmed|Memory manager not clean',s)
assert 'vm119 released' in s and re.search(r'vm119 gart=0x[0-9a-f]+ va=0x40000000 pd=0x[0-9a-f]+ cpu=1 rc=0',s)
seq=1
total=0
for i,n in enumerate([512,2048,8192,32768],1):
    def row(kind):
        rows=[l for l in s.splitlines() if f'{kind}119 trial={i} ' in l]
        assert len(rows)==1,rows
        return dict(re.findall(r'(\w+)=(\S+)',rows[0]))
    f=row('sched')
    assert int(f['start'])==seq and f['status']=='1'
    assert 0<int(f['vmid'])<8
    if i==1: assert f['verified']=='1'
    if f['verified']=='1':
        seq+=1
        assert int(f['mapping'])==seq
    seq+=1
    assert int(f['emitted'])==int(f['completed'])==seq
    v=row('shader')
    assert v['valid']==f'{n}/{n}' and int(v['seq'])==seq
    assert all(v[k]=='0' for k in ('wrong','missing','outside','inconsistent','check','guard_changes'))
    print('PASS',i,n,seq,v['masks'])
    total+=n
assert 'credits=0 rc=0' in s and 'irq114 pipe0=0x0/0x4000000/0x0 put=0' in s
assert 'kcq93 unmap=0 issued=1 check=0 result=0' in s
assert 'kiq89 stop active=0x0 mec=0x50000000 cpc=0x0' in s
assert 'kiq89 restored=0xffffff00 result=0 diagnostic stop' in s
assert 'probe with driver amdgpu failed with error -125' in s
print('PASS',total,'sums and clean stop')
