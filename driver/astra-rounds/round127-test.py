from pathlib import Path as P
from contextlib import redirect_stdout
import io,ast,re
exec(P('round127-check.py').read_text().split('if __name__')[0])
verify(P('round125-run.log').read_text())
try:verify(P('round125-target-2.log').read_text(),2)
except AssertionError:print('PASS rejected real timeout')
else:raise RuntimeError()
src=(P(P('round127-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
for i,n in enumerate(['alu','report','load','store'],1):
 code=ast.literal_eval(P('round126-'+n+'.txt').read_text().splitlines()[0])
 assert code[:code.index('0xbf810000')+1]==re.findall('0x[0-9a-f]+',src.split(f'u32 {n}126[] = {{')[1].split('};')[0])
 assert f'memcpy(mem + {256+64*i}, {n}126, sizeof({n}126))' in src
print('PASS four embedded gfx1010 programs match LLVM assembly and entry offsets')
bad=0
with redirect_stdout(io.StringIO()):
 for target in range(42,242):
    kind,pos=divmod(target-42,40)
    entry=0x40000400+kind*256
    pairs=[0,0,1,0,32][kind]
    se,sa,wgp,simd=pos//20,pos//10%2,pos%10//2,pos%4
    h=(se<<18)|(sa<<16)|(wgp<<10)|(simd<<8)
    value={2:0x12600011,4:0x12500000}.get(kind,0xcafedead)
    data=f'''bound122 begin target={target} seq=9 wide=1
code={entry:#x} output=0x40001000 lanes=32
sched119 trial=1 start=9 emitted=11 completed=11 status=1 mapping=10 verified=1 vmid=7
wave126 target={target} variant={kind} bit_index={pos} entry={entry:#x} pairs={pairs} value={value:#x} id={h:#x} se={se} sa={sa} wgp={wgp} simd={simd} wrong=0 outside=0 guard_changes=0 completed=11 rc=0
sched119 job_id_count=0 credits=0 rc=0
bound122 end target={target} seq=11 rc=0'''
    verify(data,target)
    for old,new in [('wrong=0','wrong=1'),('value='+hex(value),'value=0x1'),('status=1','status=-110'),('mapping=10','mapping=9'),('completed=11','completed=10'),('guard_changes=0','guard_changes=1')]+([('id='+hex(h)+' se=', 'id=0xffffffff se=')] if pairs else []):
        try:verify(data.replace(old,new),target)
        except AssertionError:bad+=1;continue
        raise RuntimeError(old)
print('PASS 200 synthetic capture checks and',bad,'negative cases')
