from pathlib import Path
import re
exec(Path('round127-check.py').read_text().split('if __name__')[0])
exec(Path('round131-input.py').read_text().split('if __name__')[0])
exec(Path('round131-chain.py').read_text().split('if __name__')[0])
seen=set()
prev=9
for i in range(25):
 s=Path(f'round130-batch-{i}.log' if i else 'round130-run.log').read_text()
 verify(s,0 if i else None)
 if i:prev=chain(prev,s)
 start=int(re.search(r'sched119 trial=1 start=(\d+)',s)[1])
 salt=start*0x9e3779b9 & 0xffffffff
 assert salt not in seen
 seen.add(salt)
 phases=(['before_rlc','after_rlc'] if not i else [])+['pre','post']*4
 s+=''.join(f'power131 phase={p} target=0 test\n' for p in phases)+f'input131 target=0 start={start} salt={salt:#x}\n'
 sample=re.sub(r'(first=|last=)(0x[0-9a-f]+)',lambda m:m[1]+hex((int(m[2],0)+salt)&0xffffffff),s)
 verify_vectors(sample)
 for bad in [s,sample.replace('power131 phase=pre','power131 phase=bad',1),sample.replace('salt=','salt=0 ',1)]:
    try:verify_vectors(bad)
    except AssertionError:continue
    raise RuntimeError((i,bad==s,bad==sample, bad[-450:]))
assert prev==201
print('25 real baseline batches verified, 25 synthetic salted traces passed, 75 negative tests rejected')
