from pathlib import Path as P
import re,sys,hashlib
t,p=sys.argv[1:]
s=P('round405/'+t+'-'+p+'.log').read_text()
d=P(next(x for x in s.splitlines() if x.startswith('/')))
log=(d/'log').read_text()
assert s.count('zero outstanding references')==2
assert 'PASS378 23 12' in log
assert log.count('CYAN244 permitted graphics submit')==23
assert log.count('SETTLED375 ')==23
assert log.count(f'NGG394 mask={t} late=0')==24
assert 'INIT345 reg b01c %x\n'%(0x3f0000|int(p,16)) in log
assert 'INIT345 reg b41c %x\n'%((int(t,16)<<16)|63) in log
refs=P('round394/refs').read_text().splitlines()
for j in range(1,13):
 f=d/f'level-{j:02}.rgba'
 assert f.stat().st_size==307200 and hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name in refs
temp,rpm=re.findall(r'sampled peak Tctl=([.0-9]+) C minimum fan=(\d+) RPM',log)[-1]
assert float(temp)<75 and int(rpm)>=1500
print(t,p,'12/12',temp,rpm,d.name)
