source "$(dirname "$0")/setup.sh"
before=$(cat /sys/module/amdgpu/parameters/prime_progress317)
(cd round350; python3 -I - <<'PY'
import os,subprocess as sp,runpy
data=runpy.run_path('model.py')['load']('digits.safetensors','digits.json')[0]
assert data[0]==1
for i in range(20):
 t=f'{i:02}';a=[0,0];a[i//10]=3<<(2*(i%10))
 p=sp.run(['./mlp','gpu','first'],input=data,stdout=sp.PIPE,stderr=sp.STDOUT,env=dict(os.environ,LAB_WGP391=t),timeout=6)
 l=p.stdout.decode().splitlines()
 print(t,p.returncode,l[-4:],flush=True)
 assert p.returncode==22 and l[-1]=='submit batch=0' and set(x for x in l if x.startswith('WGP391'))=={f'WGP391 {t} {a[0]:08x} {a[1]:08x}'}
PY
)
test "$before" = "$(cat /sys/module/amdgpu/parameters/prime_progress317)"
bash round318/health.sh
