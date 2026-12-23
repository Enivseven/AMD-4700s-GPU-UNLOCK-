"""Log hwmon temperatures and the last attempted test, without feeding the driver."""
from pathlib import Path
import csv,os,time,sys
root=Path(__file__).resolve().parent
boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
start=time.monotonic()
limit=float(sys.argv[1]) if len(sys.argv)>1 else 600
path=root/f'round132-thermal-{boot}-{time.time_ns()}.csv'
print(path,flush=True)
with path.open('x') as out:
    table=csv.writer(out)
    table.writerow(['boot','uptime_s','last_target_file','device','sensor','millidegrees_C'])
    while time.monotonic()-start<limit:
        files=list(root.glob('round132-target-*.log'))
        latest=max(files,key=lambda x:x.stat().st_mtime_ns).stem if files else 'none'
        stamp=round(time.clock_gettime(time.CLOCK_BOOTTIME),3)
        for f in Path('/sys/class/hwmon').glob('hwmon*/temp*_input'):
            try:
                name=(f.parent/'name').read_text().strip()
                label=f.with_name(f.name.replace('_input','_label'))
                table.writerow([boot,stamp,latest,name,label.read_text().strip() if label.exists() else f.name,int(f.read_text())])
            except (OSError,ValueError):
                continue
        out.flush()
        os.fsync(out.fileno())
        time.sleep(.25)
