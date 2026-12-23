"""Static check only, no debugfs access."""
from pathlib import Path
import re
def body(file,name):
 s=(Path('sources/linux-6.19.10')/(file+'.c')).read_text()
 return re.search(r'\b'+name+r'\([^;{}]*\)\s*\{(.*?)\n\}',s,re.S)[1]
s=body('amdgpu_smu','smu_set_funcs')
assert 'MP1_HWIP' in s and re.search(r'case IP_VERSION\(11, 0, 8\):\s*cyan_skillfish_set_ppt_funcs',s)
assert 'smu->ppt_funcs = &cyan_skillfish_ppt_funcs' in body('cyan_skillfish_ppt','cyan_skillfish_set_ppt_funcs')
t=Path('sources/linux-6.19.10/cyan_skillfish_ppt.c').read_text().split('cyan_skillfish_ppt_funcs = {')[1].split('};')[0]
for f,n,c in [('amdgpu_debugfs','amdgpu_debugfs_gfxoff_status_read','amdgpu_get_gfx_off_status'),('amdgpu_gfx','amdgpu_get_gfx_off_status','amdgpu_dpm_get_status_gfxoff'),('amdgpu_dpm','amdgpu_dpm_get_status_gfxoff','smu_get_status_gfxoff')]:
 assert c+'(' in body(f,n)
 print(n,'->',c)
for field in ('status','residency','entrycount'):
 cb='get_gfx_off_'+field
 assert cb not in t
 assert re.search(r'if \(!smu->ppt_funcs->'+cb+r'\)\s*return -EINVAL;',body('amdgpu_smu','smu_get_'+field+'_gfxoff'))
 print(cb,'missing, wrapper returns -EINVAL')
