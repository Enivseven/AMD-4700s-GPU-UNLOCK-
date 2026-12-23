regs={'CP_MEC_CNTL': 33332, 'CP_ME_CNTL': 34520, 'CP_CPC_STATUS': 33296, 'CP_CPF_STATUS': 33308, 'CP_CPC_IC_BASE_CNTL': 254264, 'CP_CPC_IC_OP_CNTL': 254268, 'CP_MEC1_INSTR_PNTR': 34464, 'CP_MEC2_INSTR_PNTR': 34468, 'CP_MEC_JT_STAT': 50388, 'CP_PFP_JT_STAT': 50380, 'CP_CE_JT_STAT': 50384, 'CP_PWR_CNTL': 49632, 'CP_CPC_BUSY_STAT': 33300, 'CP_CPC_STALLED_STAT1': 33304, 'CP_CPC_BUSY_STAT2': 33320, 'CP_GFX_HQD_MAPPED': 50128, 'CP_RB0_CNTL': 49412, 'RLC_CP_SCHEDULERS': 242344}
from pathlib import Path
import os,struct,time,subprocess
p=Path('/sys/class/drm/card0/device')
assert (p/'device').read_text().strip()=='0x13fe' and (p/'vendor').read_text().strip()=='0x1002' and (p/'driver').resolve().name=='amdgpu'
print(os.uname().nodename,os.uname().release,p.resolve().name)
for n in ('async_gfx_ring','fw_load_type'):
 f=Path('/sys/module/amdgpu/parameters')/n
 if f.exists(): print(n,f.read_text().strip())
subprocess.run(['journalctl','-k','-b','--no-pager','-g','kiq ring mec|ring gfx_.*uses|ring kiq.*uses','-n','8'])
d=Path('/sys/kernel/debug/dri/0')
for s in (d/'amdgpu_firmware_info').read_text().splitlines():
 if any(n in s.lower() for n in ('mec','pfp','ce feature','me feature')): print(s)
fd=os.open(d/'amdgpu_regs',os.O_RDONLY)
for i in range(3):
 print('sample',i)
 for n,off in regs.items():
  try: print(n,hex(struct.unpack('<I',os.pread(fd,4,off))[0]))
  except (OSError,struct.error) as e: print(n,e)
 time.sleep(.05)
os.close(fd)
