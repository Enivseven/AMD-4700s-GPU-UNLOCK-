from pathlib import Path
import re
b=Path(__file__).parent
s=(b/'round75-run.log').read_text()
def check(desc,ok):
 print('PASS' if ok else 'CHECK',desc)
w=re.findall(r'atom74 dw=(\w+) old=\w+ want=(\w+) rb=(\w+)',s)
check('54 global and MM writes',len(w)==54 and all(v==rb for _,v,rb in w))
check('16 EA views rechecked',len(re.findall(r'view=\d+ verified=16 bank=0x23cf norm=0x1f/0x47000/0x0/0x8001',s))==16 and 'atom75 rechecked=16' in s)
check('TCC held and restored','gl2c_enabled=0xffff eligible_slots=16' in s and 'tcc window ran=1 after=0xff00 user_after=0x0' in s and 'restored=0xffffff00 final=0xffffff00' in s)
check('no MODE1 or kernel warning','skip APU reset' in s and not re.search('MODE1 reset|WARNING:|BUG:|Oops:',s))
for phase in ('before-prime','after-prime'):
 m=re.search(r'atom74 '+phase+r' (.*)',s)
 print(phase,m[1] if m else 'missing')
for i in range(16):
 m=re.search(r'check gl2c\[%d\] tag=(\w+)/(\w+) cycles=(\S+) rb=(\S+)'%i,s)
 a=re.search(r'idle gl2c\[%d\] slots=(\S+)'%i,s)
 p=re.search(r'perf: gl2c\[%d\] req=(\d+) miss=(\d+) mc_rdreq=(\d+) retdata=(\d+)'%i,s)
 if m and a and p:
  print(i,'tag',m[1]==m[2],'clocked',all(map(int,m[3].split(','))),'selectors',m[4],'idle',a[1],'prime',','.join(p.groups()))
for line in s.splitlines():
 if re.search('prime: op=|prime: (iu )?phase=(idle|prime)|route (idle|prime)|probe with driver|perf: window=(idle|prime)',line):print(line.split('amdgpu: ')[-1])
print('EA error snapshots',sorted(set(re.findall(r'ea44 phase=\w+ view=\d+ credit=\w+ err=(\w+)',s))))
