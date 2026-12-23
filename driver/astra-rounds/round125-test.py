from pathlib import Path as P
import ast
exec(P('round125-check.py').read_text().split('if __name__')[0])
verify(P('round124-run.log').read_text())
try:verify(P('round124-target-41.log').read_text(),41)
except AssertionError:print('PASS rejected real timeout')
else:raise RuntimeError()
assert int(ast.literal_eval(P('round113-asm.txt').read_text().splitlines()[0])[17],16)==0xbf810000
print('Synthetic end-only fixtures')
for target in [42,43,44,62,81]:
 data=f'''bound122 begin target={target} seq=9 wide=1
code=0x40000400 output=0x40001000 lanes=32
sched119 trial=1 start=9 emitted=11 completed=11 status=1 mapping=10 verified=1 vmid=7
end125 target={target} bit_index={target-42} entry=0x40000400 changed=0 completed=11 rc=0
sched119 job_id_count=0 credits=0 rc=0
bound122 end target={target} seq=11 rc=0'''
 verify(data,target)
 for old,new in [('changed=0','changed=1'),('status=1','status=-110'),('mapping=10','mapping=9'),('completed=11','completed=10'),('entry=0x40000400','entry=0x40000000'),('lanes=32','lanes=512')]:
  try:verify(data.replace(old,new),target)
  except AssertionError:continue
  raise RuntimeError(old)
print('PASS 30 rejection cases')
