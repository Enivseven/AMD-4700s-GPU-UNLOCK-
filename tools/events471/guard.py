"""Supervise a userspace workload. Do not wrap module operations."""
import os,signal,subprocess,sys,time
from pathlib import Path
def sensor(name):
    p,=[f.parent for f in Path('/sys/class/hwmon').glob('hwmon*/name') if f.read_text().strip()==name]
    return p
def check(temp,rpm):
    stats,=Path('/sys/fs/btrfs').glob('*/devinfo/*/error_stats')
    errors=stats.read_text().splitlines()
    if len(errors)!=5 or any(int(x.split()[1]) for x in errors) or 'blocked=0 other=0' not in Path('/sys/module/amdgpu/parameters/prime_progress317').read_text():
        raise RuntimeError('storage or GPU stop')
    if not 0<temp<75000 or rpm<1500:
        raise RuntimeError(f'cooling stop Tctl={temp} rpm={rpm}')
def main():
    cpu,fan=sensor('k10temp'),sensor('it8772')
    def sample():
        if (cpu/'temp1_label').read_text().strip()!='Tctl':raise RuntimeError('sensor changed')
        t=int((cpu/'temp1_input').read_text())
        r=int((fan/'fan3_input').read_text())
        return t,r
    t,r=sample()
    check(t,r)
    if t>=70000:raise SystemExit('Wait for Tctl below 70 C')
    watch=subprocess.Popen(['journalctl','-k','-b','-n0','-f','--no-pager','-o','cat','--grep','(?i)btrfs (error|warning|critical)|i/o error|ata[0-9].*(error|fail|reset)|csum failed|page fault|gpu reset|failed command:|forced readonly|ring \\S+ (?:timeout\\b|timed out)|Fence fallback timer expired|unrecovered scheduler timeout|native wait reached|capped wait without ring progress|blocking further native|failed to clear page tables|vm204 rejected|vm205 pending|GPU recovery failed|VM_L2_PROTECTION_FAULT_STATUS: 0x0*[1-9a-f]|amdgpu.*(?:\\*ERROR\\*|\\bBUG:|\\bWARNING:)'],stdout=subprocess.PIPE)
    import select
    dev=Path('/sys/bus/pci/devices/0000:01:00.0')
    vlim,glim=[int((dev/('mem_info_'+k+'_total')).read_text()) for k in ('vram','gtt')]
    assert vlim==256*1024**2 and glim>256*1024**2
    tele=open('samples','x',buffering=1)
    start=time.monotonic()
    p=subprocess.Popen(sys.argv[1:],start_new_session=True)
    try:
        while p.poll() is None:
            if watch.poll() is not None or select.select([watch.stdout],[],[],0)[0]:
                raise RuntimeError('kernel warning or monitor exited')
            v,f=sample()
            vr,gt=[int((dev/('mem_info_'+k+'_used')).read_text()) for k in ('vram','gtt')]
            now=time.monotonic()
            print(now,v,f,vr,gt,file=tele)
            if vr>=vlim*.85 or gt>=glim*.75 or now-start>=28 or Path('../../../STOP').exists() or now-float(__import__('json').loads(Path('../../../latest').read_text())['mono'])>2:
                raise RuntimeError('memory, time or monitor stop')
            t,r=max(t,v),min(r,f)
            check(v,f)
            time.sleep(.05)
    finally:
        watch.terminate();tele.close()
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(4)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait(4)
        print(f'sampled peak Tctl={t/1000} C minimum fan={r} RPM',flush=True)
    return p.returncode
if __name__=='__main__':sys.exit(main())
