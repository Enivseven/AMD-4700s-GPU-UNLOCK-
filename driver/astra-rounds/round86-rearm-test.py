from pathlib import Path
import tempfile,subprocess,re
b=Path(__file__).parent
src=(Path((b/'round86-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static int gfx10_rb84_prepare('):src.index('static int gfx_v10_0_cp_gfx_resume(struct amdgpu_device *adev)\n{')]
regs=sorted(set(re.findall(r'mm[A-Z0-9_]+',fn)))
c=r'''
#include <stdint.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
typedef uint32_t u32;
struct ring {struct {int ready;} sched;int use_doorbell;};
struct amdgpu_device {struct {unsigned num_gfx_rings;struct ring gfx_ring[1]; struct {struct ring ring;} kiq[1];} gfx;struct {int load_type;} firmware;};
#define AMDGPU_FW_LOAD_DIRECT 0
#define CP_GFX_HQD_HQ_STATUS0__QUEUE_IDLE_MASK 0x40000000
#define gfx10_atom_trace_enabled(a) 1
#define gfx10_4700s_tcc_profile(a) 1
#define atom75_enabled() 1
#define dev_info(...)
#define udelay(x)
int prime_queue_trace=1,prime_ring_trial=1,prime_scratch_first=1,prime_ring_perf=1,prime_fetch_detail=1,prime_rb_mode=2,prime_aux_ic=2,amdgpu_async_gfx_ring;
enum {'''+','.join(regs)+r''',N};
u32 regs[N];int writes,drop;
#define RREG32_SOC15(a,b,i) regs[i]
#define WREG32_SOC15(a,b,i,v) do{assert(i==mmCP_RB_ACTIVE && v==0 && !writes++);if(!drop)regs[i]=regs[mmCP_GFX_HQD_ACTIVE]=0;}while(0)
'''+fn+r'''
void reset(void){memset(regs,0,sizeof(regs));writes=drop=0;regs[mmCP_RB_ACTIVE]=regs[mmCP_GFX_HQD_ACTIVE]=1;regs[mmCP_ME_CNTL]=0x15000000;regs[mmCP_GFX_HQD_HQ_STATUS0]=0x40000000;}
int main(void){
struct amdgpu_device a={0};a.gfx.num_gfx_rings=1;
for(int j=0;j<N;j++){reset();regs[j]=~0u;assert(gfx10_rb84_prepare(&a)==-EBUSY && !writes);}
reset();assert(gfx10_rb84_prepare(&a)==0 && writes==1);
reset();regs[mmCP_RB_ACTIVE]=regs[mmCP_GFX_HQD_ACTIVE]=0;assert(!gfx10_rb84_prepare(&a) && !writes);
reset();drop=1;assert(gfx10_rb84_prepare(&a)==-EIO && writes==1);
reset();regs[mmCP_GFX_HQD_CE_RPTR]=1;assert(gfx10_rb84_prepare(&a)==-EBUSY && !writes);
reset();prime_rb_mode=1;assert(gfx10_rb84_prepare(&a)==-EINVAL && !writes);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['gcc','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('PASS',len(regs),'invalid register cases, active, inactive, ignored clear, occupied CE, wrong mode')
