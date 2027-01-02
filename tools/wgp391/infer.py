import os,re,sys,socket,subprocess as sp,runpy
from pathlib import Path
assert os.getuid()!=0 and __debug__
board,mode="4700S","first"
import math,json
pixels,count,width=runpy.run_path('model.py')['load'](*sys.argv[3:5])
assert board in ('BC250','4700S') and mode in ('first','all')
local=board=='4700S'
n=pixels[0]
assert 1<=n<=6
if local:
 stop=runpy.run_path('../round318/markers.py')['STOP']
 cursor=Path('../round318.cursor').read_text().strip()
def health():
 if local:
  s=sp.check_output(['journalctl','-k','-b','-o','cat','--no-pager','--after-cursor='+cursor],text=True,timeout=3)
  assert s and not stop.search(s)
health()
sys.path.insert(0,str(Path('../round318').resolve()))
from window import Window
progress=Window(sys.argv[1],'compute')
def observe(n):
 log=sp.check_output(['journalctl','-k','-b','-o','cat','--no-pager','--after-cursor='+sys.argv[2]],text=True,timeout=3)
 progress.observe(n,log)
a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
p=sp.Popen(['./mlp','gpu' if local else 'bc250',mode],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.STDOUT,env=dict(os.environ,CYAN_SUBMIT_FD=str(b.fileno())),pass_fds=(b.fileno(),))
p.stdin.write(pixels);p.stdin.flush()
lines=[]
def read():
 l=p.stdout.readline().decode().strip()
 assert l,'unexpected end'
 lines.append(l)
 if not l.startswith(('device[','row ')):print(l,file=sys.stderr,flush=True)
 return l
try:
 while True:
  l=read()
  if l.startswith('compute family='):break
  assert l.startswith(('device[','Vulkan first device ','amdgpu: clock crystal frequency is 0,'))
 assert sum(x.startswith('Vulkan first device 1002:'+('13fd ' if local else '13fe ')) for x in lines)==1
 m=re.fullmatch(r'compute family=(\d+) queues=(\d+) flags=(0x[0-9a-f]+)',l)
 assert m and int(m[2])>0 and int(m[3],16)&3==(2 if local else 3)
 if local:assert l=='compute family=1 queues=1 flags=0xe'
 for i in range(n):
  t=os.environ["LAB_WGP391"];idx=int(t);assert 0<=idx<20 and t==f"{idx:02}" and n==1
  masks=[0,0];masks[idx//10]=3<<(2*(idx%10))
  assert read()==f"WGP391 {t} {masks[0]:08x} {masks[1]:08x}"
  assert read()==f'submit batch={i}'
  health()
  observe(i)
  a.send(b'C' if local else b'G');p.stdin.write(b'C');p.stdin.flush()
  l=read()
  while l==f"WGP391 {t} {masks[0]:08x} {masks[1]:08x}":l=read()
  assert l=="CYAN244 permitted compute submit"
  assert read()==f'complete batch={i} checked=1344 guards=64'
  observe(i+1)
 scores=[]
 for r in range(32):
  fields=read().split()
  assert fields[:2]==['row',str(r)] and len(fields)==12
  row=list(map(float.fromhex,fields[2:]))
  assert all(map(math.isfinite,row)) and not any(row[width:])
  if r<count:scores.append(row[:width])
 assert p.wait(timeout=4)==0 and not p.stdout.read()
 health()
finally:
 p.stdin.close()
 if p.poll() is None:p.wait(timeout=4)
Path(sys.argv[1],"count").write_text(str(n))
print(json.dumps(dict(logits=scores,classes=[max(range(width),key=row.__getitem__) for row in scores]),allow_nan=False))
