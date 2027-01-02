"""Read-only fence observations. Never authorize a submission or release."""
from pathlib import Path
import re,sys
def numbers(field,widths):
 parts=field.split(',')
 if len(parts)!=len(widths):raise ValueError('bad field count')
 values=[]
 for item,bits in zip(parts,widths):
  if not re.fullmatch(r'0|[1-9][0-9]{0,19}',item) or int(item)>=1<<bits:
   raise ValueError('malformed scalar')
  values.append(int(item))
 return tuple(values)
def parse(line,old=False):
 middle='other' if old else 'holds'
 m=re.fullmatch(r'v=1 blocked=([01]) '+middle+r'=([0-9]+) gfx=(\S+) compute=(\S+)\n?',line)
 if not m:raise ValueError('bad snapshot')
 widths=(64,64,32,32,32,1) if old else (64,4,1,32,32,32,32,1)
 return int(m[1]),numbers(m[2],(64 if old else 32,))[0],numbers(m[3],widths),numbers(m[4],widths)
def classify(row):
 n,vmid,has,vm,target,processed,written,sampled=row
 if not n:
  if vmid or has or vm or target:raise ValueError('targets without precommit')
  return 'no precommit'
 if not vmid or (not has and vm):raise ValueError('invalid VM metadata')
 if not sampled:return 'no progress sample for target'
 if processed!=written:return 'processor and writeback differ'
 if processed==target:return 'final sequence observed'
 if has and processed==vm:return 'VM-stage sequence observed'
 return 'other sequence observed'
def summarize(first,detail,last):
 a=parse(first,True)
 b=parse(detail)
 if a!=parse(last,True) or a[0]!=b[0]:raise ValueError('snapshot changed')
 for older,new in zip(a[2:],b[2:]):
  if older[0]!=new[0] or older[2:]!=new[4:]:raise ValueError('inconsistent progress')
 return dict(blocked=b[0],holds=b[1],other_ring=a[1],gfx=classify(b[2]),compute=classify(b[3]))
if __name__=='__main__':
 root=Path('/sys/module/amdgpu/parameters')
 old=root/'prime_progress317'
 print(summarize(old.read_text(),(root/'prime_stages341').read_text(),old.read_text()))
