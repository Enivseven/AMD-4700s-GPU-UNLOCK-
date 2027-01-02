"""Offline-only expected profiles derived from the accepted 19-location capture."""
from pathlib import Path as P
import contextlib,io,re,runpy
audit=runpy.run_path('round408/audit.py')['audit']
original=P('round408/lab1/round318-run.log').read_text()
for bank in (14,13,11,7):
 lab=P('round408/lab'+str(bank))
 assert (lab/'bank').read_text().strip()==str(bank)
 assert f'slot408={bank} ' in (lab/'round318-once.sh').read_text()
 assert f'round408/audit.py {bank}\n' in (lab/'round318-probe.sh').read_text()
 assert f'{bank}-00f' in (lab/'round394/run.sh').read_text()
 s=original.replace('slot408 begin mask=0x1 ',f'slot408 begin mask={bank:#x} ')
 i=next(i for i in range(4) if not bank>>i&1)
 for b in range(4):
  se,sa=divmod(b,2);v=0 if b==i else 2
  s=re.sub(fr'(perf: CC se{se} sh{sa} .*?user_rb=)\S+',lambda m:m[1]+hex(v<<16),s)
  s=re.sub(fr'(perf: SE{se} SH{sa} WGP masks: .*?USER inactive=)\S+ active=\S+',lambda m:m[1]+f'{v:#x} active={31^v:#x}',s)
  s=re.sub(fr'slot408 bank={b} expected=\S+ observed=\S+',f'slot408 bank={b} expected={v<<16:#x} observed={v<<16:#x}',s)
 def replace(m):
  pair=[int(m[k],0)&~0x20002 for k in (2,3)]
  if m[1]=='4':pair[i//2]|=2<<(16*(i%2))
  return f'raw132 target=320 trial={m[1]} se0={pair[0]:#x} se1={pair[1]:#x}'
 s=re.sub(r'raw132 target=320 trial=(\d+) se0=(\S+) se1=(\S+)',replace,s)
 with contextlib.redirect_stdout(io.StringIO()):
  audit(s,bank)
  for wrong in [x for x in (14,13,11,7) if x!=bank]:
   try:audit(s,wrong)
   except AssertionError:continue
   raise RuntimeError('wrong profile accepted')
 print('Synthetic profile',bank,'slot 1 WGP',5*i+1,'accepted, other three rejected')
