import os,sys,hashlib,socket,subprocess as sp,re,time
from pathlib import Path
assert os.getuid()!=0 and __debug__ and Path('/sys/bus/pci/devices/0000:01:00.0/device').read_text().strip()=='0x13fe'
pairs=set(Path('pairs').read_text().splitlines())
a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
p=sp.Popen(['./game'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(b.fileno(),),env=dict(os.environ,CYAN_SUBMIT_FD=str(b.fileno()),LD_PRELOAD=os.path.abspath('controls.so')+':'+os.path.abspath('capture.so')))
def give(c):
 p.stdin.write(c);p.stdin.flush()
def read():
 l=p.stderr.readline().decode().strip()
 assert l,'unexpected end'
 return l
def expect(l):
 s=read()
 if s!=l:raise RuntimeError((l,s[:80]))
try:
 pre=[]
 for _ in range(160):
  s=read()
  assert s.startswith('INIT345 '),s[:80]
  pre.append(s)
  if s=='INIT345 end':break
 assert pre==Path('expected-init.txt').read_text().splitlines()
 expect('CYAN305 linear presentation 192x144 usage=0x12')
 expect('SDL Vulkan 1002:13fe')
 uploaded=False
 for i in range(120):
  draws=[]
  while True:
   l=read()
   if l==f'READY {i}':break
   if l.startswith('BOUND241 '):
    _,n,sh=l.split(' ',2)
    digest=hashlib.sha256(sh.encode()).hexdigest()
    assert digest in pairs and 0<int(n)<=65536,(i,n,digest)
    draws.append((int(n),digest));continue
   if re.fullmatch('LATE254 stage=(ngg|vs) min=[0-9]+ spi=f stage_mask=[0-9a-f]+ before=[0-9]+ after=0',l) or l=='cyan234 guarded buffer lowering':continue
   if l.startswith('MOVE '):print(l);continue
   assert not uploaded and l=='cyan227 view 140x140 pitch=192 format=44',l[:80]
   expect('CYAN245 DMA 140x140 src_pitch=140 dst_pitch=192')
   a.send(b'U');uploaded=True
  assert uploaded and 0<len(draws)<100
  a.send(b'G');give(b'G')
  expect('CYAN244 permitted graphics submit')
  data=p.stdout.read(110592)
  message=read()
  assert message.startswith(f'VISIBLE {i} '),message[:80]
  expect(f'SAMPLE {i}')
  assert len(data)==110592 and len(set(data[::4]))>1
  print('FRAME',i,len(draws),sum(x[0] for x in draws),hashlib.sha256(str(draws).encode()).hexdigest(),hashlib.sha256(data).hexdigest(),message.split()[-1],len(set(d for _,d in draws)),flush=True)
  give(b'N' if i<119 else b'Q')
 assert p.wait(timeout=4)==0 and not p.stderr.read() and not p.stdout.read()
 print('PASS 120')
finally:
 p.stdin.close()
 if p.poll() is None:p.wait(timeout=4)
