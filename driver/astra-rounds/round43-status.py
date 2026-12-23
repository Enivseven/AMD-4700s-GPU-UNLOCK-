from pathlib import Path
import re,csv
b=Path(__file__).parent
rows=[]
for p in sorted(b.glob('round*-2*.log')):
 if not re.fullmatch('round(?:3[6-9]|4[012]|41upper)-2.*',p.name): continue
 s=p.read_text()
 if 'tcc window ran=1 after=0xff00 user_after=0x0' not in s: continue
 for phase in ('after-reset','after-golden','pre','prepare','idle','prime'):
  m=re.search(r'phase='+phase+r' status2=(0x\w+)',s)
  assert m,(phase,p)
  v=int(m[1],16)
  rows.append([p.name,phase,hex(v),*[(v>>i)&1 for i in [15,16,20,30]]])
with (b/'round43-status.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['capture','phase','GRBM_STATUS2','UTCL2_BUSY','EA_BUSY','EA_LINK_BUSY','CPG_BUSY']);w.writerows(rows)
for phase in sorted({r[1] for r in rows}):
 selected=[r for r in rows if r[1]==phase]
 print(phase,len(selected),set(tuple(r[2:]) for r in selected))
