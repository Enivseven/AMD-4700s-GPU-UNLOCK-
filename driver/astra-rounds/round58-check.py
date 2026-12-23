"""Cross-check the saved hardware run against its isolated build and boot record."""
from pathlib import Path
import re,subprocess
root=Path(__file__).parent
d=Path((root/'round57-build-dir.txt').read_text().strip())/'amd/amdgpu'
def read(name):return (root/name).read_text()
state=read('round58-state.txt')
log=read('round58-run.log')
passive=read('round58-read.txt')
assert state.splitlines()[0]==passive.split()[1]==read('round53-cold.txt').split()[1]
bid=re.search(r'Build ID: (\w+)',subprocess.check_output(['readelf','-n',d/'amdgpu.ko'],text=True))[1]
assert bytes.fromhex(state.split('\n-1\n')[1].split('/sys/')[0])[16:].hex()==bid
assert '\nlive\n0\nY\n-1\n' in state
assert "msg33 [('0xffffffff', 2000)]" in passive
def stamp(pattern):
    lines=[x for x in log.splitlines() if pattern in x]
    assert len(lines)==1,lines
    return float(lines[0].split(']')[0][1:])
start=stamp('register mmio size: 524288')
end=stamp('msg33 first=0xffffffff last=0xffffffff polls=2000 unavailable=2000 ready=0')
stamp('memsize=0x100 scratch7=0x0 scratch11=0x0 scratch12=0x0 scratch13=0x0')
stamp('pos=0xfff0000 signature=ff ff ff ff all_ff=1')
stamp('probe with driver amdgpu failed with error -22')
assert 'primed=' not in log
hdr=(d/'amdgpu_discovery.h').read_text()
def value(k):
    x,y=re.search(r'#define DISCOVERY_TMR_'+k+r'\s+\((\d+) << (\d+)\)',hdr).groups()
    return int(x)<<int(y)
length=value('SIZE')
pos=(0x100<<20)-value('OFFSET')
assert pos==0xfff0000 and length==10240
print('Build ID',bid)
print('MMIO log to poll log, seconds',round(end-start,6))
print('Discovery VRAM offsets',hex(pos),hex(pos+length-1),'bytes',length)
print('Conditional UMA interval',hex(0x460000000+pos),hex(0x460000000+pos+length-1))
