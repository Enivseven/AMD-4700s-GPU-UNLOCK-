"""Supervise a userspace workload. Do not wrap module operations."""
import os,signal,subprocess,sys,time
from pathlib import Path
def sensor(name):
    p,=[f.parent for f in Path('/sys/class/hwmon').glob('hwmon*/name') if f.read_text().strip()==name]
    return p
def check(temp,rpm):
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
    p=subprocess.Popen(sys.argv[1:],start_new_session=True)
    try:
        while p.poll() is None:
            v,f=sample()
            t,r=max(t,v),min(r,f)
            check(v,f)
            time.sleep(.25)
    finally:
        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(4)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait(4)
        print(f'sampled peak Tctl={t/1000} C minimum fan={r} RPM',flush=True)
    return p.returncode
if __name__=='__main__':sys.exit(main())
