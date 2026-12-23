"""Offline cross-check of archived driver branches and Robin3/P5 RLC command calls."""
from pathlib import Path
import struct,json
p=Path('logs/xtensa')
r=Path('extracted/smu/comparison/robin3.body.bin').read_bytes()
d=Path(json.loads(next(p.glob('bc250*queues.json')).read_text())['file']).read_bytes()
def lit(data,pc):
 assert data[pc]&15==1
 return struct.unpack_from('<I',data,((pc+3)&~3)+4*(int.from_bytes(data[pc+1:pc+3],'little')-65536))[0]
def calls(data,target):
 return [i for i,x in enumerate(data[:-2]) if x&63==37 and (i&~3)+4+4*(int.from_bytes(data[i:i+3],'little',signed=True)>>6)==target]
for data,t in [(r,0x2c0c4),(d,0x2c404)]:
 assert lit(data,t+11)==0x113ae00 and lit(data,t+14)==0x113b200
 assert data[t+20:t+53]==d[0x2c418:0x2c439]
 print(hex(t),'raw call8',*[hex(x) for x in calls(data,t)])
assert r[0x2c7d5:0x2c7f3]==d[0x2cb15:0x2cb33]
def ordered(f,*keys):
 s=Path(f).read_text()
 i=0
 for key in keys:
  i=s.index(key,i)+len(key)
  print(Path(f).name,s.count('\n',0,i)+1,key)
ordered('logs/amdgpu-journal.txt','0x1002:0x13FE','psp_v11_0_8','88.6.0','SMU is initialized successfully','ring gfx_0.0.0')
ordered(next(Path('sources/linux-v6.19.10-upstream-audit').rglob('amdgpu_psp.c')),'case IP_VERSION(11, 0, 8):','psp->autoload_supported = false;')
for v in ['7.3.5','7.3.6']:
 f=f'sources/linux-v{v}/drivers/gpu/drm/amd/amdgpu/gfx_v10_0.c'
 ordered(f,'static void gfx_v10_0_rlc_smu_handshake_cntl','mmRLC_PG_CNTL','rlc_pg_cntl |= 0x800000','static void gfx_v10_0_rlc_start','if (!(amdgpu_pp_feature_mask & PP_GFXOFF_MASK))','gfx_v10_0_rlc_smu_handshake_cntl(adev, false)','RLC_ENABLE_F32, 1','static int gfx_v10_0_rlc_resume','adev->psp.autoload_supported','adev->gfx.rlc.funcs->stop(adev)','adev->gfx.rlc.funcs->start(adev)','gfx_v10_0_init_golden_registers(adev)','gfx_v10_0_constants_init(adev)','r = gfx_v10_0_rlc_resume(adev)','r = gfx_v10_0_cp_resume(adev)')
