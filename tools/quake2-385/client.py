import os,subprocess as sp,sys,time,socket,ctypes as c,hashlib
from pathlib import Path as P
target=sys.argv[1]
assert __debug__ and target in ('bc','gpu','play') and os.getuid()!=0
bc=target=='bc'
test=target!='play'
assert P('/sys/bus/pci/devices/0000:01:00.0/device').read_text().strip()==('0x13fe' if bc else '0x13fd')
if not bc:
 sys.path.insert(0,str(P('../../round318').resolve()))
 from observe import snapshot,check,settled
 before=snapshot()
 check(before,before,0,0)
if test:
 assert int(os.environ['DISPLAY'][1:].split('.')[0])>=90
 x=c.CDLL('libX11.so.6');t=c.CDLL('libXtst.so.6')
 x.XOpenDisplay.restype=c.c_void_p
 d=c.c_void_p(x.XOpenDisplay(None));assert d.value
 def key(k,state):
  assert t.XTestFakeKeyEvent(d,x.XKeysymToKeycode(d,k),state,0)
  x.XSync(d,0)
 def focus():
  a=c.c_ulong();b=c.c_ulong();ch=c.POINTER(c.c_ulong)();n=c.c_uint()
  assert x.XQueryTree(d,x.XDefaultRootWindow(d),c.byref(a),c.byref(b),c.byref(ch),c.byref(n))
  for i in range(n.value):
   title=c.c_char_p()
   if x.XFetchName(d,ch[i],c.byref(title)) and title.value and b'quake' in title.value.lower():
    x.XSetInputFocus(d,ch[i],2,0);x.XSync(d,0);return
  raise RuntimeError('No game window')
 def shot(n):
  time.sleep(.04)
  data=sp.check_output(['./grab'],timeout=3)
  assert len(data)==320*240*4
  P(f'frame{n}.rgba').write_bytes(data)
  print('SHOT',n,hashlib.sha256(data).hexdigest(),flush=True)
a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
r,w=os.pipe()
args='./quake2 +set vid_renderer vk +set vid_fullscreen 0 +set r_mode 0 +set r_msaa_samples 0 +set r_vsync 0 +set r_anisotropic 0 +set vk_texturemode VK_NEAREST +set vk_lmaptexturemode VK_NEAREST +set s_initsound 0 +set ogg_enable 0 +set vid_maxfps 30 +set cl_maxfps 30 +exec play384.cfg +map demo1'.split()
if not test:
 args[args.index("s_initsound")+1]="1"
 os.environ.pop("SDL_AUDIODRIVER",None)
env=dict(os.environ,Q2_LINEAR='1',Q2_SERIAL=str(r),CYAN_SUBMIT_FD=str(b.fileno()))
p=sp.Popen(args,stdin=sp.DEVNULL,stdout=open('engine.log','wb'),stderr=sp.PIPE,pass_fds=(b.fileno(),r),env=env)
os.close(r)
count=frames=serial=0
fresh=False
ready=permitted=mask=False
try:
 for raw in p.stderr:
  l=raw.decode(errors='replace').strip()
  if not l.startswith(('cyan227 ','CYAN245 ','SPAN371 ','DESC346 ','BACK347 ','DESC347 ','LATE254 ')):print(l,flush=True)
  if l.startswith('INIT345 reg b01c '):
   assert l=='INIT345 reg b01c 3f0003'
   assert not ready and not permitted
   mask=fresh=True
  if l.startswith('Q2READY '):
   if fresh and serial and l in ("Q2READY 1 0","Q2READY 1 1"):
    print("Renderer restarted after",count,"completed submissions",flush=True)
    serial=0
   fresh=False
   assert mask and not ready and not permitted and l==f'Q2READY {serial+1} {l[-1]}' and l[-1] in '01'
   if test:assert count<900 and frames<145
   ready=True
   if l[-1]=='1':
    frames+=1
    if test:
     if frames==12:focus()
     if frames in [30,75,108]:shot(frames)
     if frames==35:key(119,1)
     if frames==69:key(119,0)
     if frames==115:key(0xffc6,1)
     if frames==118:key(0xffc6,0)
   if not bc:
    check(before,snapshot(),0,0)
    if test or count<12 or count%30==0:os.fsync(1)
   time.sleep(.06 if count<8 else .012)
   a.send(b'G');os.write(w,b'G')
  elif l.startswith('CYAN244'):
   assert ready and not permitted and l=='CYAN244 permitted graphics submit'
   permitted=True
  elif l.startswith('Q2DONE '):
   assert permitted and l==f'Q2DONE {serial+1} 0'
   if not bc:before=settled(before,1,0)
   count+=1;serial+=1;ready=permitted=False
 assert p.wait(timeout=5)==0 and not ready and frames>0
 if test:assert frames>=115
 print('PASS384',count,frames)
finally:
 os.close(w)
 if p.poll() is None:
  try:p.wait(timeout=2)
  except sp.TimeoutExpired:p.terminate();p.wait(timeout=4)
