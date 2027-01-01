"""Check one isolated native marker. A precommit record is software intent only."""
from pathlib import Path
import re, sys
RINGS = {"compute":"comp_1.0.0", "graphics":"gfx_0.0.0"}
STOP = re.compile(r"WARNING:|kernel BUG|\bBUG:|GPU reset|page fault|leaking bo va|failed to clear page tables|Oops:|queue not drained|timed out|hardware fence pending|blocking further native|deferred native|native wait reached|vm204 rejected|vm205 pending|ring \S+ timeout|GPU Recovery Failed|GFXHUB fault|native213 unrecovered",re.I)
def check(log, result, kind):
    match=STOP.search(log)
    if match:
        raise ValueError(f'unsafe kernel window ({match[0]})')
    lines=result.splitlines()
    for evidence in ('amdgpu 3.64 id=13fd family=143 accel=1 va_alignment=4096',
                     f'Submitting one {kind} IB','Fence complete, GPU marker and 1023 guards correct',
                     f'Native {kind} write PASS'):
        if lines.count(evidence)!=1:
            raise ValueError(f'missing or duplicate marker evidence: {evidence}')
    if not re.search(r'^sequence=[0-9]+$',result,re.M):
        raise ValueError('missing userspace sequence')
    messages=[line.partition('4700S prime: ')[2] for line in log.splitlines()
              if 'amdgpu 0000:01:00.0:' in line and '4700S prime: ' in line]
    records=[s for s in messages if s.startswith(('vm204 ring=','vm218 precommit'))]
    if len(records)!=2:
        raise ValueError('missing or ambiguous VMID evidence, do not resubmit')
    alloc=re.fullmatch(r'vm204 ring=(\S+) id=([1-3]) root_valid=1 prior_flush=[01]',records[0])
    commit=re.fullmatch(r'vm218 precommit ring=(\S+) vmid=([1-3]) fence=(\d+) ibs=1',records[1])
    if not alloc or not commit or alloc[1]!=RINGS[kind] or commit[1]!=alloc[1] or commit[2]!=alloc[2]:
        raise ValueError('allocation and precommit evidence disagree')
    if int(commit[3])>0xffffffff:
        raise ValueError('invalid fence sequence')
    return f'{kind} vmid={commit[2]} precommit_fence={commit[3]} marker_and_guards=pass'
if __name__=='__main__':
    if sys.argv[1]=='health':
        match=STOP.search(Path(sys.argv[2]).read_text())
        if match: raise SystemExit(f'Stopping on kernel record: {match[0]}')
        sys.exit(0)
    kind,window,client=sys.argv[1:]
    print(check(Path(window).read_text(),Path(client).read_text(),kind))
