from pathlib import Path
import re,csv
root=Path(__file__).resolve().parent
def capture(n):return next(root.glob(f'round{n}-2*.log')).read_text()
s=capture(34)
for pattern,n in [(r'inputs row=.*',16),(r'decoder view=.*',112),(r'map view=.*',16)]:
 data=re.findall(pattern,s)
 assert len(data)==n and data==re.findall(pattern,capture(32))
assert not re.search('WARNING:|BUG:|Oops:',s)
assert 'ea mismatch=0x0 restore_bad=0x0' in s
assert len(re.findall(r'check gl2[ac].*cycles=[1-9]\d*,[1-9]\d*,[1-9]\d*,[1-9]\d*',s))==20
full=re.findall(r'ea\[(\d+)\] id=88 idle=(\d+) prime=(\d+)',s)
assert full==[(str(i),'0','0') for i in range(16)]
a={(int(p),int(e)):(int(r),list(map(int,d.split(',')))) for p,e,r,d in re.findall(r'ea phase=(\d+) id=(\d+) ref=(\d+) data=([0-9,]+)',s)}
assert len(a)==178
with (root/'round34-events.csv').open('w') as f:
 out=csv.writer(f);out.writerow(['phase','selector','grbm_cycles',*[f'ea{i}' for i in range(16)]])
 for p in (0,1):
  for e in range(89):
   ref,counts=a[p,e]
   assert ref>0 and counts==([ref]*16 if e in (0,65) else [0]*16)
   out.writerow(['after_timeout' if p else 'idle',e,ref,*counts])
print('All 896 decoder words, 16 range views and 16 source/GC/MM triples retained. 2848 EA samples checked, 32 full-window samples checked.')
