"""Static source ordering plus offline ATOM branch selection. No hardware I/O."""
from pathlib import Path
import re,struct
p=Path('sources/linux-6.19.10')
dev=(p/'amdgpu_device.c').read_text()
disc=(p/'amdgpu_discovery.c').read_text()
def ordered(text,*needles):
 pos=0
 for n in needles:
  pos=text.index(n,pos)
  print(text.count('\n',0,pos)+1,n)
ordered(disc,'int amdgpu_discovery_set_ip_blocks','case CHIP_CYAN_SKILLFISH:', 'default:', 'r = amdgpu_discovery_reg_base_init(adev);','discovery failed: %d','return r;')
ordered(dev,'r = amdgpu_discovery_set_ip_blocks(adev);','adev->num_ip_blocks = 0;', 'return r;', 'amdgpu_get_bios(adev)', 'r = amdgpu_device_ip_early_init(adev);','return r;', 'if (amdgpu_device_need_post(adev))','r = amdgpu_device_asic_init(adev);')
log=Path('logs/ssd-evidence/c03-post-preparation-driver-probe.txt').read_text()
ordered(log,'BAR5[0x14c]=0x00000000','get invalid ip discovery binary signature','discovery failed: -22','Fatal error during GPU init')
assert 'GPU posting now' not in log
a=(p/'atom.c').read_text()
ordered(a,'int amdgpu_atom_asic_init','ps[0] = cpu_to_le32(CU32(hwi + ATOM_FWI_DEFSCLK_PTR))','ps[1] = cpu_to_le32(CU32(hwi + ATOM_FWI_DEFMCLK_PTR))','amdgpu_atom_execute_table(ctx, ATOM_CMD_INIT, ps, 16)')
h=(p/'atom.h').read_text()
def const(n):return int(re.search(r'#define\s+ATOM_'+n+r'\s+(\w+)',h)[1],0)
for label,d in [('BC ROM',next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()),('BC VFCT',Path('logs/physical-comparison-dec08/bc250-live-vfct.bin').read_bytes()[104:])]:
 w=lambda i:struct.unpack_from('<H',d,i)[0]
 info=w(w(w(72)+32)+const('DATA_FWI_PTR'))
 ps=[struct.unpack_from('<I',d,info+const('FWI_DEF'+k+'CLK_PTR'))[0] for k in 'SM']
 pc=w(w(w(72)+30)+4)
 assert d[pc+9:pc+16]==bytes.fromhex('4be50004492e00')
 align=re.findall(r"\{([0-7, ]+)\}",a.split("atom_dst_to_src[8][4] = {")[1].split("};")[0])
 assert int(align[(0xe5>>3)&7].split(",")[0xe5>>6])==const("SRC_BYTE24")
 assert ps==[20000,20000] and not (ps[0]>>24 & 4)
 print(label,ps,'would test scratch, short branch excluded for these arguments')
