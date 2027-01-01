"""Validate one isolated graphics frame. Precommit is software intent."""
import re
stop = re.compile(r"WARNING:|kernel BUG|\bBUG:|GPU reset|page fault|leaking bo va|failed to clear page tables|Oops:|queue not drained|timed out|hardware fence pending|blocking further native|deferred native|native wait reached|vm204 rejected|vm205 pending|ring \S+ timeout|GPU Recovery Failed|GFXHUB fault|native213 unrecovered",re.I)
def require(value,reason):
    if not value: raise ValueError(reason)
def frame(log,previous=None):
    require(not stop.search(log),'kernel health failure')
    events=[]
    for line in log.splitlines():
        if 'amdgpu 0000:01:00.0:' not in line:continue
        msg=line.partition('4700S prime: ')[2]
        if msg.startswith(('vm204 ring=', 'ctx235 ', 'vm218 precommit')):events.append(msg)
    seq=[]
    reloads=0
    for i in range(2):
        require(bool(events),'missing allocation')
        m=re.fullmatch(r'vm204 ring=gfx_0\.0\.0 id=([123]) root_valid=1 prior_flush=[01]',events.pop(0))
        require(m,'allocation invalid or out of order')
        vmid=int(m[1])
        if events and events[0]==f'ctx235 tagged graphics reload vmid={vmid}':
            reloads+=1
            events.pop(0)
        elif i or previous is not None:
            raise ValueError('missing tagged reload for same-context job')
        require(bool(events),'missing precommit')
        m=re.fullmatch(r'vm218 precommit ring=gfx_0\.0\.0 vmid=([123]) fence=(\d+) ibs=2',events.pop(0))
        require(m and int(m[1])==vmid and int(m[2])<2**32,'invalid precommit')
        fence=int(m[2])
        if previous is not None:
            require(previous[0]==vmid and (previous[1]+2)%2**32==fence,'unexpected VMID or fence progression')
        previous=(vmid,fence)
        seq.append(fence)
    require(not events,'extra records')
    return previous,seq,reloads
