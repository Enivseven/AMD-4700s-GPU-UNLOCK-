import os,time,sys,subprocess as sp,select,shlex,re,json
from pathlib import Path as P
def get(path,default='-'):
 try:return P(path).read_text().strip()
 except (FileNotFoundError,PermissionError,OSError):return default
def sensor(name):
 p,=[i.parent for i in P('/sys/class/hwmon').glob('*/name') if get(i)==name]
 return p
cpu,fan=sensor('k10temp'),sensor('it8772')
stats,=P('/sys/fs/btrfs').glob('*/devinfo/*/error_stats')
gpu=P('/sys/bus/pci/devices/0000:01:00.0')
mod=P('/sys/module/amdgpu')
assert get(cpu/'temp1_label')=='Tctl'
folder=get('../round377/witness.txt').splitlines()[1]
assert re.fullmatch('/tmp/quake-4700s[.][a-zA-Z0-9]{8}',folder)
assert get('/proc/sys/kernel/random/boot_id')!='c4e588bd-4dde-47b9-afe0-66709b934244'
name=folder+'/diag471-'+get('/proc/sys/kernel/random/boot_id')[:8]
P('remote').write_text(name+'\n')
recv="""import sys,time,os
with open(sys.argv[1],'x') as out:
 for line in sys.stdin:
  out.write('%.6f '%time.time()+line);out.flush();os.fsync(out.fileno())
  print('ok',flush=True)
 out.write('EOF\\n')
"""
child=sp.Popen(['./bc','python3 -u -c '+shlex.quote(recv)+' '+name],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
journal=sp.Popen(['journalctl','-k','-b','-n0','-f','--no-pager','-o','short-monotonic'],stdout=sp.PIPE)
os.set_blocking(journal.stdout.fileno(),False)
sys.path.insert(0,str(P(__file__).resolve().parent))
import diagnostics
bad=re.compile(r'BTRFS (error|warning|critical)|I/O error|ata\d+.*(error|fail|reset)|csum failed|failed command:|forced readonly|page fault|GPU reset|queue not drained|deferred native|hardware fence pending|kernel BUG|Oops:|watchdog:.*lockup|machine check|hardware error|rcu:.*stall|general protection fault|ring .*timed out|GPU fault|thermal.*critical|'+diagnostics.EXTRA,re.I)
log=open('idle.jsonl','x',buffering=1)
start=time.monotonic();lastphase='';i=0
def send(row):
 line=json.dumps(row,separators=(',',':'))+'\n'
 log.write(line);child.stdin.write(line);child.stdin.flush()
 if not select.select([child.stdout],[],[],3)[0] or child.stdout.readline().strip()!='ok':raise RuntimeError('lost witness')
 P('latest.tmp').write_text(line);P('latest.tmp').replace('latest')
try:
 buf=b''
 while True:
  phase=get('phase','preflight');tm=time.monotonic()
  if journal.poll() is not None:raise RuntimeError('journal stopped')
  buf+=journal.stdout.read() or b''
  *lines,buf=buf.split(b'\n')
  events=[];fail=[]
  for line in lines:
   line=line.decode(errors='replace')
   if bad.search(line):fail.append('kernel');events.append(line[:250])
   elif re.search('vm218 precommit|native176 open|native.*release|runtime suspend|runtime resume|amdgpu.*(ERROR|WARNING)',line):events.append(line[:220])
  t=int(get(cpu/'temp1_input'));rpm=int(get(fan/'fan3_input'))
  errors=[int(x.split()[1]) for x in get(stats).splitlines()]
  progress=get(mod/'parameters/prime_progress317')
  refs=get(mod/'refcnt')
  if not 0<t<75000 or rpm<1500:fail.append('cooling')
  if any(errors) or len(errors)!=5:fail.append('storage')
  if 'blocked=1' in progress:fail.append('driver')
  if phase.startswith('idle') and (refs!='0' or 'blocked=0 other=0' not in progress or get(mod/'parameters/slot408')!='4'):fail.append('idle-state')
  counters=get(mod/'parameters/prime_events471')
  if phase.startswith(('idle','stress-','vk-','confirmed-')):
   try:diagnostics.validate(counters)
   except ValueError as exc:fail.append(str(exc))
  row=dict(driver_events=counters,i=i,time=round(time.time(),3),mono=round(tm,3),phase=phase,vr=get(gpu/'mem_info_vram_used'),gtt=get(gpu/'mem_info_gtt_used'),t=t,rpm=rpm,refs=refs,progress=progress,pm=get(gpu/'power/runtime_status'),suspended=get(gpu/'power/runtime_suspended_time'),errors=errors,events=events,fail=fail)
  if fail:P('STOP').write_text(str(row))
  send(row)
  if phase!=lastphase or i%120==0 or fail:print(i,phase,t,rpm,refs,row['pm'],fail,flush=True)
  lastphase=phase;i+=1
  if phase=='finish' or fail:break
  time.sleep(max(.01,tm+(.025 if phase.startswith('vk-') else .20)-time.monotonic()))
finally:
 if get('phase')!='finish' and not P('STOP').exists():P('STOP').write_text('monitor lost')
 journal.terminate();child.stdin.close();child.wait(timeout=5)
