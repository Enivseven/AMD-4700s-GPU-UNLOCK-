from pathlib import Path
import re,subprocess
b=Path(__file__).resolve().parent
def read(n):return (b/n).read_text()
states=[]
for n in (72,73):
    d=Path(read(f"round{68 if n==72 else 73}-build-dir.txt").strip())/'amd/amdgpu'
    log=read(f'round{n}-run.log')
    identity=bytes.fromhex(''.join(read(f'round{n}-state.txt').splitlines()[5:]))[16:].hex()
    assert identity in subprocess.check_output(['readelf','-n',d/'amdgpu.ko'],text=True)
    views=re.findall(r'perf: atom61 phase=(\w+) view=(\d+) hdr277a=0x0 atom277b=(0x\w+) misc=0xde03ff0 burst=0x20082008 credit=0x3f3f3f4f',log)
    assert len(views)==64 and set(views)=={(p,str(i),hex(n-72)) for p in ['baseline','armed','post','late'] for i in range(16)}
    assert 'op=0x2 primed=0 waited=50000' in log and 'route prime cpg_tciu=4' in log
    rows={p:int(s,16) for p,s in re.findall(r'ea44 phase=(\w+) ns=\S+ status2=(0x\w+)',log)}
    assert len(rows)==4
    states.append(rows)
    print(n,identity,len(views),'indexed samples',rows)
assert [int(i) for i in re.findall(r'link73 sample=(\d+) atom277b=0x1 status2=0x108008',log)]==[0,1,2]
assert 'failed to unhalt cp gfx' not in log and '(-110) failed to load pfp fw' in log
for p,s in states[0].items():
    assert s^states[1][p]==0x10000 and states[1][p]&0x110000==0x100000
print('All phases lost EA_BUSY and retained EA_LINK_BUSY')
