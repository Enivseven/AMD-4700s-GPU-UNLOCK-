from pathlib import Path
import re,io,contextlib
exec(Path('round133-check.py').read_text().split('if __name__')[0])
ids=set()
total=0
for t in range(1,41,2):
 s=Path(f'round133-target-{t}.log').read_text()
 with contextlib.redirect_stdout(io.StringIO()):verify(s,t)
 codes=set()
 for a,b in re.findall(r'raw132 target=\d+ trial=\d+ se0=(\w+) se1=(\w+)',s):
  for se,x in enumerate((a,b)):
   m=int(x,0)
   if m:
    assert m.bit_count()==1
    codes.add((se,m.bit_length()-1))
 assert len(codes)==1 and not (codes & ids)
 ids.update(codes)
 total+=sum(int(x) for x in re.findall(r' valid=(\d+)/',s))
print(len(ids),sorted(ids),total)
assert len(ids)==20 and total==870400
for t in range(304,321,4):
 s=Path(f'round133-target-{t}.log').read_text()
 verify(s,t)
 a,b=re.search(r'raw132 target=\d+ trial=4 se0=(\w+) se1=(\w+)',s).groups()
 assert sum(int(x,0).bit_count() for x in (a,b))==t-300
 total+=1920
print('Individual plus ramp sums',total)
assert total==880000
