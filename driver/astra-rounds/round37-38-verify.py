from pathlib import Path
import re,sys
for num in sys.argv[1:]:
 p,=Path(__file__).parent.glob('round'+num+'-2*.log')
 s=p.read_text()
 print(p.name)
 assert not re.search(r'WARNING:|BUG:|Oops:|unexpected TCC',s)
 for key in ['tcc window ran=1 after=0xff00 user_after=0x0','restored=0xffffff00 final=0xffffff00 user=0x0','gl2c_enabled=0xffff eligible_slots=16','TCC diagnostic stop before CP unhalt']:
  assert key in s,key
 rb={'37':'0x3,0x2,0x23,0x7c','38':'0x77,0x78,0x79,0x7a'}[num]
 checks=re.findall(r'check gl2c\[(\d+)\] tag=\S+ cycles=([0-9,]+) rb=(\S+)',s)
 assert {int(x) for x,_,_ in checks}==set(range(16))
 assert all(r==rb and len(c.split(','))==4 and min(map(int,c.split(',')))>0 for _,c,r in checks)
 assert s.count('perf: idle gl2c[')==16
 idle=int(re.search(r'window=idle .*?grbm_count=(\d+)',s)[1])
 prime=int(re.search(r'window=prime .*?grbm_count=(\d+)',s)[1])
 for i,v in re.findall(r'idle gl2c\[(\d+)\] slots=(\S+)',s):
  expected=idle if num=='38' and int(i) in (3,8,9,12,13) else 0
  assert v==f'0,{expected},0,0',(i,v)
 if num=='38':
  old=next(p.parent.glob('round33-2*.log')).read_text()
  assert {int(i) for i in re.findall(r'perf: gl2c\[(\d+)\] ib_stall=[1-9]',old)}=={0,2,3,8,9,12,13}
  for i,v in re.findall(r'perf: gl2c\[(\d+)\] (.*) masked=0',s):
   expected=prime if int(i) in (3,8,9,12,13) else 0
   assert v==f'ib_req=0 ib_stall={expected} ib_tag=0 ib_cm=0' 
 rows=re.findall(r'perf: gl2c\[(\d+)\] (.*) masked=0',s)
 assert len(rows)==16
 print('cycles',re.search(r'window=prime .*?grbm_count=(\d+)',s)[1], 'active',[(i,x) for i,x in rows if re.search('=[1-9]',x)])
 print('GL2A',re.findall(r'perf: gl2a\[(\d+)\] busy=(\d+)',s))
