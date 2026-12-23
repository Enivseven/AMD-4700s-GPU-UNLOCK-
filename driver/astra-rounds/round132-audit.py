from pathlib import Path
import re
d=Path.home()/'4700s-rlc-test'
def fields(line):return {k:int(v,0) for k,v in re.findall(r'(\w+)=(0x[0-9a-f]+|[0-9]+)',line)}
run=(d/'run902.log').read_text()
assert 'pg=0x800008' in run
assert re.findall(r'bound122 end target=(\d+) seq=\d+ rc=0',run)==['62','64','144','66','146','124','126']
mapped=[fields(l) for l in (d/'map20.log').read_text().splitlines() if 'wave126 target=' in l]
assert sorted(v['target'] for v in mapped)==list(range(122,162,2))
raw=[0,1,2,8,9,24,25,0,9,16]
for v in mapped:
 i=(v['target']-122)//2
 assert v['value']==0x12600011 and not (v['wrong'] or v['guard_changes'] or v['rc'])
 assert v['se']==i//10 and v['sa']*16+v['wgp']==raw[i%10]
print('20 sums, distinct raw locations',len({(v['se'],v['sa'],v['wgp']) for v in mapped}),'outside',sum(v['outside'] for v in mapped))
s=(d/'vec-single-wgp.log').read_text()
assert s.count('wrc=0')==16
assert not re.search(r'(?:wrong|missing|guard_changes|inconsistent|outside|rc)=[1-9-]',s)
a=re.findall(r'valid=(\d+)/(\d+)',s)
assert len(a)==32 and all(x==y for x,y in a)
print('full vector sums',sum(int(x) for x,_ in a))
