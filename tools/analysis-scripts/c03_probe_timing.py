"""Separate trace-local intervals from journal-versus-trace timestamp differences."""
from pathlib import Path
import re,decimal
D=decimal.Decimal
p=Path('logs')
report=(p/'physical-comparison-dec08/ssd-status-before-combined-c03-test.md').read_text()
boot='696fe0a5e4f74946be7a50ae792fb54c'
line=next(l for l in report.splitlines() if boot in l and 'uptime 17.149' in l)
times=list(map(D,re.findall(r'\b\d+\.\d{3}\b',line)))
assert len(times)==4
reply=D(re.search('queue 3 request at (36.474) s',report)[1])
print('Reported boot',boot,'failed before queue 3 reply by',reply-times[0],'s, failures span',times[-1]-times[0],'s')
stamps=[]
for label,t in zip(('rreg','selectors'),times[2:]):
 text=(p/f'ssd-evidence/c03-stock-discovery-{label}.trace').read_text()
 rows=re.findall(r'\[(\d+)\].*? (\d+\.\d+): amdgpu_device_([rw])reg: 0x13fd, (0x\w+), (0x\w+)',text)
 assert len(set(r[0] for r in rows))==1
 assert str(len(rows))+'/'+str(len(rows)) in text
 reads=[(D(s),int(a,16),int(v,16)) for _,s,k,a,v in rows if k=='r']
 assert len(reads)==2562 and [r[1:] for r in reads]==[(0x16061,0xffffffff),(0xde3,256)]+[(1,0xffffffff)]*2560
 first,size,last=[reads[i][0] for i in [0,1,-1]]
 assert first<=size<=last
 stamps.append(first)
 print(label,'CPU',rows[0][0],'ready to size us',(size-first)*10**6,'all reads us',(last-first)*10**6,'nominal journal minus last ms',(t-last)*1000)
print('Journal separation minus first-read separation ms',1000*((times[-1]-times[-2])-(stamps[-1]-stamps[-2])))
src=Path('sources/amdgpu_discovery.c').read_text()
assert re.search(r'msg = RREG32\(mmMP0_SMN_C2PMSG_33\);\s+if \(msg & 0x80000000\)\s+break;\s+msleep\(1\);',src)
