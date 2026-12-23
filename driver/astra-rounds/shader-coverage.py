"""Show observed HW_ID fields separately from completed dispatches."""
import re
from pathlib import Path
for n in range(95,117):
    p=Path(__file__).with_name(f'round{n}-run.log')
    if not p.exists(): continue
    build={107:106,111:110}.get(n,n)
    completed=set()
    for line in p.read_text().splitlines():
        if 'native116 trial=' in line:
            f=dict(re.findall(r'(\w+)=(\d+)',line))
            t=int(f['trial'])
            if int(f['start'])==t and int(f['emitted'])==int(f['completed'])==t+1 and f['status']=='1':
                completed.add(t)
        if f'shader{build} ' not in line or ' masks=' not in line: continue
        fields=dict(re.findall(r'(\w+)=(\S+)',line))
        masks=[int(v,0) for v in fields['masks'].split('/')]
        assert len(masks)==4
        trial=int(fields.get('trial',0))
        expect=((0xa0+build-100 if n>=100 else int(str(n),16))<<24)+0xcafe+trial
        valid,total=map(int,fields['valid'].split('/'))
        if n==103 and trial==3:
            passed=int(fields['fence'],0)==expect and fields['missing']=='32' and fields['guard_changes']=='0' and fields['check']=='0'
            print(f'R103 no-store control pass={passed}, no placement ID expected')
            continue
        fence_ok=(trial in completed and int(fields['seq'])==trial+1 if n==116
                  else int(fields['fence'],0)==expect)
        passed=(fence_ok and valid==total and fields['check']=='0' and fields['guard_changes']=='0'
                and all(fields.get(k,'0')=='0' for k in ('wrong','outside','inconsistent','missing')))
        print(f'R{n} trial={trial or 1} valid={valid}/{total} dispatch_pass={passed}')
        seen=set()
        for i,mask in enumerate(masks):
            for bit in range(20):
                if mask&(1<<bit):
                    seen.add((i,bit//4))
                    print(f'  SE{i//2} SA{i%2} WGP{bit//4} SIMD{bit%4}')
        print(f'  observed pairs={len(seen)} of 20, individual CU pass count unknown')
