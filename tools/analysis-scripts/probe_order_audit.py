"""Cross-check PCI probe order without loading the archived donor module."""
from pathlib import Path
import subprocess,hashlib,re
p=Path('logs/ssd-evidence')
ko,=p.glob('*.ko')
data=ko.read_bytes()
print(ko,hashlib.sha256(data).hexdigest())
assert b'Preflight stop:' in data and b'4700S pre-discovery' not in data and b'pre-discovery BAR5' not in data
for fn,expected in [('amdgpu_pci_probe',['pci_enable_device','amdgpu_driver_load_kms','drm_dev_register','pci_disable_device']),('amdgpu_driver_load_kms',['amdgpu_device_init','amdgpu_device_detect_runtime_pm_mode'])]:
 text=subprocess.check_output(['objdump','-dr','--disassemble='+fn,ko],text=True)
 lines=text.splitlines()
 selected=[]
 for i,line in enumerate(lines):
  if re.search(r'\bcall\b',line) and any('\t'+name+'-0x4' in lines[i+1] for name in expected):
   selected.append(lines[i+1].split()[-1].split('-')[0])
   print(*lines[i:i+2],sep='\n')
 assert selected==expected
 if fn=='amdgpu_pci_probe':
  assert re.search(r'2e197:.*jne\s+2e1c7',text) and re.search(r'2e1b1:.*cmp\s+\$0xfffffff5',text)
s=(p/'c03-post-preparation-driver-probe.txt').read_text()
events=re.findall(r'^\[\s*([0-9.]+)\] .*?amdgpu: (.*)$',s,re.M)
t=[float(a) for a,b in events if 'pre-discovery BAR5' in b]
assert len(t)==20 and t==sorted(t)
print('BAR sample interval seconds',t[0],t[-1])
for a,b in events:
 if 'discovery failed' in b:
  assert float(a)>t[-1]
  print(a,b)
