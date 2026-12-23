from pathlib import Path
import collections,json,subprocess,re,statistics
b=Path(__file__).resolve().parent
def read(n):return (b/n).read_text()
state=read('round66-state.txt').splitlines()
log=read('round66-run.log')
post=read('round66-post.txt')
mod=Path(read('round65-build-dir.txt').strip())/'amd/amdgpu/amdgpu.ko'
bid=re.search(r'Build ID: (\w+)',subprocess.check_output(['readelf','-n',mod],text=True))[1]
assert bytes.fromhex(' '.join(state[5:]))[16:].hex()==bid
assert state[1:5]==['live','0','Y','-1']
assert post.splitlines()[0]==state[0] and 'Kernel driver in use: nouveau' in post
assert 'Kernel driver in use: amdgpu' not in post
assert log.count('initializing kernel modesetting')==1
assert 'msg33 first=0xffffffff last=0xffffffff polls=2000 unavailable=2000 ready=0' in log
assert 'signature=ff ff ff ff all_ff=1' in log and 'probe with driver amdgpu failed with error -22' in log
assert 'atom277b=' not in log and 'primed=' not in log
samples=re.findall(r'\[\s*([0-9.]+)\].*early65 poll=(\d+) gc=unavailable fb=0xffffffff status2=0xffffffff',log)
assert [int(n) for t,n in samples]==[1,64,512,2000]
print('Loaded',bid,'GC sample span',round(float(samples[-1][0])-float(samples[0][0]),6),'seconds')
h=collections.defaultdict(list)
for row in map(json.loads,read('round66-history.jsonl').splitlines()):
    if 'amdgpu 0000:01:00.0:' in row['MESSAGE']:
        h[row['_BOOT_ID']].append((int(row['__MONOTONIC_TIMESTAMP']),row['MESSAGE']))
times=[];delays=[]
for boot,entries in h.items():
    first,mmio,fail=sorted(entries)[:3]
    assert 'initializing kernel modesetting' in first[1] and '0x1002:0x13fd' in first[1].lower()
    assert 'register mmio base:' in mmio[1] and 'get invalid ip discovery binary signature' in fail[1]
    times.append(first[0]/1e6)
    delays.append((fail[0]-mmio[0])/1000)
print(len(h),'boot IDs with 13fd first probe and invalid discovery signature')
for k,x in [('first probe (seconds since boot)',times),('MMIO log to invalid signature (ms)',delays)]:
    print(k,'min/median/max',min(x),statistics.median(x),max(x))
