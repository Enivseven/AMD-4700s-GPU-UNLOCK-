from pathlib import Path
import re,csv,collections
b=Path(__file__).parent
s=next(b.glob("round42-2*.log")).read_text()
ref={}; local={}
for l in (b/'bc250-index43.txt').read_text().splitlines():
 i=int(l.split()[0].split('=')[1])
 for k,v in re.findall(r'r([a-f0-9]{4})=(0x[0-9a-f]+)',l): ref[i,int(k,16)]=int(v,16)
for i,r,vs in re.findall(r'before gl2[ac]\[(\d+)\] (2e00|2e20)\.\.\w+ ([0-9a-f ]+)',s):
 for j,v in enumerate(vs.split()):local[int(i),int(r,16)+j]=int(v,16)
for l in s.splitlines():
 m=re.search(r'(?:cache|map) view=(\d+) (.*)',l)
 if not m:continue
 for k,v in re.findall(r'(\w+)=(0x[0-9a-f]+)',m[2]):
  reg=dict(hw=0x500a,user=0x500b,gb=0x13de,ea_en=0x151a,ea_credits=0x189a,ea_misc=0x14a2,cgts=0x500c).get(k)
  if reg:local[int(m[1]),reg]=int(v,16)
for r,vs in re.findall(r'seg1 (2d80|2d90|50a8): ([a-f0-9 ]+)',s):
 for j,v in enumerate(vs.split()):local[0,int(r,16)+j]=int(v,16)
for i,v in re.findall(r'perf: chc\[(\d+)\].*chc_status=0x0/(0x\w+)',s):local[int(i),0x2dc1]=int(v,16)
keys=sorted(ref.keys() & local.keys())
assert all((i,r) in keys for n,start,count in [(16,0x2e00,13),(4,0x2e20,7)] for i in range(n) for r in range(start,start+count))
with (b/'round43-comparison.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['view','dword','4700s','bc250','xor'])
 for k in keys:w.writerow([k[0],hex(k[1]),hex(local[k]),hex(ref[k]),hex(local[k]^ref[k])])
print(len(keys),'compared',sum(local[k]==ref[k] for k in keys),'equal')
for diff,n in collections.Counter((hex(k[1]),hex(local[k]),hex(ref[k])) for k in keys if local[k]!=ref[k]).items():print(diff,n)
