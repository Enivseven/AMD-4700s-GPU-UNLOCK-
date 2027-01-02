from pathlib import Path
import time
def hw(name):
    h,=[p.parent for p in Path('/sys/class/hwmon').glob('hwmon*/name') if p.read_text().strip()==name]
    return h
fan=hw('it8772')
cpu=hw('k10temp')
if (cpu/'temp1_label').read_text().strip()!='Tctl':raise SystemExit('Missing Tctl')
for _ in range(60):
    speeds=[int((fan/f'fan{i}_input').read_text()) for i in [2,3]]
    if speeds[1]<1500:raise SystemExit(f'Check motherboard fans before testing. RPM readings {speeds}')
    v=int((cpu/'temp1_input').read_text())
    if not 0<v<80000:raise SystemExit(f'Pause at Tctl {v/1000} C')
    if v<63000:break
    time.sleep(1)
else:raise SystemExit('Tctl remained elevated')
