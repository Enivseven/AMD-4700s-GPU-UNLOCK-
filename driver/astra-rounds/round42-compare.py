from pathlib import Path
import subprocess,sys,re
b=Path(__file__).parent
for n,addr in [('41upper','46fd80000'),('42','46fd95000')]:
 p,=b.glob(f'round{n}-2*.log')
 s=p.read_text()
 assert f'local PFP verified addr=0x{addr} bytes=263168 io=1' in s
 assert f'pfp=0x{addr} ' in s
 if n=='42': assert 'placement bo=0x46fd80000 offset=0x15000 ic=0x46fd95000' in s
 subprocess.run([sys.executable,b/'verify-gl2c-window.py',n,'0x2,0x6,0x5,0x1c'],check=True)
 for i in range(4):
  assert f'perf: idle gl2a[{i}] slots=0,0,0,0' in s
  c,r=re.search(rf'check gl2a\[{i}\] tag=\S+ cycles=(\S+) rb=(\S+)',s).groups()
  assert len(c.split(','))==4 and min(map(int,c.split(',')))>0 and r=='0x7,0x8,0x9,0xa'
 print('address',addr,'busy slices',re.findall(r'perf: gl2c\[(\d+)\] busy=[1-9]',s),flush=True)
 for line in s.splitlines():
  if re.search(r'perf: (gl2a\[\d+\] dest|chc\[\d+\].*chc_status=0x0/0x[1-9])',line):print(line.split('4700S ')[-1],flush=True)
