"""Check dual-window GL2C controls, selector reads, all views and mask restoration."""
from pathlib import Path
import re,sys
def verify(path,selectors):
 s=path.read_text()
 assert not re.search('BUG:|WARNING:|Oops:|unexpected TCC',s)
 for key in ['tcc window ran=1 after=0xff00 user_after=0x0','restored=0xffffff00 final=0xffffff00 user=0x0','gl2c_enabled=0xffff eligible_slots=16','TCC diagnostic stop before CP unhalt']:
  assert key in s,key
 def rows(pattern):
  data=re.findall(pattern,s)
  assert len(data)==16 and sorted(int(x[0]) for x in data)==list(range(16)),pattern
  return {int(i):xs for i,*xs in data}
 checks=rows(r'check gl2c\[(\d+)\] tag=\S+ cycles=([0-9,]+) rb=(\S+)')
 for c,r in checks.values():
  assert len(c.split(','))==4 and min(map(int,c.split(',')))>0 and r==selectors,(c,r)
 idle=rows(r'idle gl2c\[(\d+)\] slots=([0-9,]+)')
 prime=rows(r'perf: gl2c\[(\d+)\] (.*) masked=0')
 print(path.name,selectors)
 for i in range(16):
  a=list(map(int,idle[i][0].split(',')))
  b=list(map(int,re.findall('=([0-9]+)',prime[i][0])))
  assert len(a)==len(b)==4
  if any(a+b): print(i,a,prime[i][0])
 for line in s.splitlines():
  if re.search(r'perf: (window=(idle|prime)|gl2a\[[02]\] busy|route prime)|prime: (op=|phase=prime )',line):print(line.split('4700S ')[-1])
if __name__=='__main__':
 path,=Path(__file__).parent.glob('round'+sys.argv[1]+'-2*.log')
 verify(path,sys.argv[2])
