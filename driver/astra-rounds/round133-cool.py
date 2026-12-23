from pathlib import Path
import time
sensor,=[p.parent/'temp1_input' for p in Path('/sys/class/hwmon').glob('hwmon*/name') if p.read_text().strip()=='k10temp']
assert (sensor.parent/'temp1_label').read_text().strip()=='Tctl'
for _ in range(90):
    v=int(sensor.read_text())
    if not 0<v<90000:raise SystemExit(f'Stopping tests at Tctl {v/1000} C')
    if v<70000:break
    time.sleep(1)
else:raise SystemExit('Tctl remained elevated')
