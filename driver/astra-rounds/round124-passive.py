import mmap,struct
from pathlib import Path
p=Path('/sys/bus/pci/devices/0000:01:00.0')
assert (p/'device').read_text().strip()=='0x13fd' and (p/'vendor').read_text().strip()=='0x1002'
assert (p/'driver').resolve().name=='amdgpu' and (p/'compute_test').exists()
assert (p/'power_state').read_text().strip()=='D0' and (p/'enable').read_text().strip()=='1'
assert (p/'resource5').stat().st_size==524288
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='e306bb49-f7ab-464b-a71f-7e5c966120dc'
with (p/'resource5').open('rb',buffering=0) as f,mmap.mmap(f.fileno(),524288,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as m:
 for base,regs in [(0xa000,{0x4c19:'LB_CNTL',0x4c43:'PG_CNTL',0x4c4e:'WGP_STATUS',0x4c4f:'LB_INIT_WGP_MASK',0x4c50:'LB_ALWAYS_ACTIVE_WGP_MASK',0x4c53:'PG_ALWAYS_ON_WGP_MASK',0x4c54:'MAX_PG_WGP',0x4cda:'LB_WGP_STAT'}),(0x1260,{0x1275:'SPI_LB_WGP_MASK',0x1277:'SPI_PG_MASK',0x127b:'SPI_CSQ_ACTIVE',0x1287:'SPI_LB_DATA_PERWGP_WAVE_CS',0x1bb6:'STATIC_SE0',0x1bb7:'STATIC_SE1'})]:
  for off,name in regs.items():
   print(f'{base+off:04x} {name} {struct.unpack_from("<I",m,4*(base+off))[0]:08x}')
