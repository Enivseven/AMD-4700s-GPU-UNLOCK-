"""Preserve only relevant GPU probe evidence from retained kernel journals."""
import subprocess,json,re
from pathlib import Path
lines = subprocess.check_output(['journalctl','_TRANSPORT=kernel','--no-pager','-o','json','--output-fields=MESSAGE,_BOOT_ID','-g',r'amdgpu 0000:01:00.0|psp_v11_0_8|PCIE GART of']).splitlines()
active={}
found=[]
for line in lines:
    r=json.loads(line)
    boot=r['_BOOT_ID']
    m=r['MESSAGE']
    if 'initializing kernel modesetting' in m:
        active[boot]=[]
    if boot not in active: continue
    a=active[boot]
    if re.search('initializing kernel modesetting|detected ip block number 3|disabled ip block|VRAM: |GART: |PCIE GART of|gfxhub FB verified|psp reg |trust OS ready|PSP create ring|stop psp ring|PSP firmware loading|init of IP block|firmware.fw_buf|probe with driver|4700S prime: (fw_bo|mp0|psp )',m):
        a.append(f"{int(r['__MONOTONIC_TIMESTAMP'])/1e6:.6f} {m}")
    if 'probe with driver' in m or 'Initialized amdgpu' in m:
        if '0X13FD' in a[0].upper() and any('<psp_v11_0_8>' in s for s in a):
            found.append(boot+'\n'+'\n'.join(a))
        del active[boot]
print('\n\n'.join(found))
