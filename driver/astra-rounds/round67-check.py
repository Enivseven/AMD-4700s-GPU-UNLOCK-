from pathlib import Path
import subprocess,re
b=Path(__file__).resolve().parent
def read(n):return (b/n).read_text()
for rnd,tag in [(66,'round66-file'),(67,'round67')]:
    state=read(tag+'-state.txt').splitlines()
    log=read(tag+'-run.log')
    assert state[:5]==[read('round66-state.txt').splitlines()[0],'live','0','Y','2']
    mod=Path(read(f'round{rnd}-build-dir.txt').strip())/'amd/amdgpu/amdgpu.ko'
    bid=re.search(r'Build ID: (\w+)',subprocess.check_output(['readelf','-n',mod],text=True))[1]
    assert bytes.fromhex(''.join(state[5:]))[16:].hex()==bid
    assert log.count('initializing kernel modesetting')==1
    assert log.count('detected ip block number')==7
    assert 'disabled ip block: 5 <gfx_v10_0>' in log and 'disabled ip block: 6 <sdma_v5_0>' in log
    for phase in ['before-early','after-early']:
        assert f'file66 phase={phase} size=0x100 fb=0xffffffff status2=0xffffffff' in log
    assert 'diagnostic stop rc=-5' in log and 'probe with driver amdgpu failed with error -5' in log
    assert 'before-sw' not in log and 'primed=' not in log
    assert ('GPU psp mode1 reset' in log)==(rnd==66)
    if rnd==67:
        assert 'file67 early diagnostic cleanup, no APU reset' in log
        assert 'mode1 reset' not in log.lower()
    assert not re.search('BUG:|WARNING:|Oops:|panic|hung task',log)
    print(tag,bid,'seven file records, GC unavailable both phases, reset messages',log.lower().count('mode1 reset'))
