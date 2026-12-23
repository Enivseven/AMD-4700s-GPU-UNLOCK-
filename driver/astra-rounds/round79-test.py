from pathlib import Path
import tempfile,subprocess
b=Path(__file__).parent
src=(Path((b/'round79-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static int gfx10_first_ring_perf('):src.index('#undef PRIME_COUNTER')]
c=r'''
#include <stdint.h>
#include <errno.h>
#include <assert.h>
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_device {u32 reg_offset[1][1][1];};
struct amdgpu_ring {struct amdgpu_device *adev; u64 gpu_addr; u32 *ring;};
struct gfx10_prime_counter {u32 select,event;};
enum {CPF_PERFCOUNTER0,CPF_PERFCOUNTER1,CPG_PERFCOUNTER0,CPG_PERFCOUNTER1,mmCP_RB0_BASE,mmCP_RB0_BASE_HI,mmGRBM_GFX_INDEX,mmCP_PERFMON_CNTL};
#define CPF_PERF_SEL_TCIU_READ_REQUEST_SENT 23
#define CPF_PERF_SEL_GUS_READ_REQUEST_SEND 16
#define CPG_PERF_SEL_TCIU_READ_REQUEST_SENT 50
#define CPG_PERF_SEL_GUS_READ_REQUEST_SENT 35
#define CP_PERFMON_CNTL__PERFMON_STATE_MASK 3
#define CP_PERFMON_CNTL__SPM_PERFMON_STATE_MASK 12
#define CP_PERFMON_CNTL__PERFMON_SAMPLE_ENABLE_MASK 16
#define CP_PERFMON_STATE_START_COUNTING 1
#define CP_PERFMON_STATE_STOP_COUNTING 2
#define CP_PERFMON_STATE_DISABLE_AND_RESET 0
#define PRIME_COUNTER(x,y) {x,y}
#define GC_HWIP 0
#define mmCP_PERFMON_CNTL_BASE_IDX 0
#define IS_ALIGNED(x,a) (!((x)&((a)-1)))
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*x))
#define U32_MAX UINT32_MAX
#define dev_info(...)
#define mutex_lock(x) assert(!held++)
#define mutex_unlock(x) assert(held--==1)
#define RREG32(x) regs[x]
#define WREG32(x,y) do{if(!drop || (y)!=50) regs[x]=y;}while(0)
#define RREG32_SOC15(a,b,x) regs[x]
#define WREG32_SOC15(a,b,x,v) regs[x]=v
#define gfx_v10_0_select_se_sh(...) regs[6]=0
#define gfx10_prime_monitor(a,v) do {assert(held);regs[6]=0;regs[7]=v;}while(0)
#define gfx10_vm_wait(a,v) assert(held)
#define gfx10_vm_read(a,b,c) 123
u32 regs[]={9,8,7,6,0x6490,0,42,0};
int held,n,drop,rc;
int amdgpu_ring_test_ring(struct amdgpu_ring *r){assert(!held && regs[6]==42 && regs[7]==1 && regs[0]==23 && regs[1]==16 && regs[2]==50 && regs[3]==35);n++;return rc;}
'''+fn+r'''
int main(void){
struct amdgpu_device a={0};struct amdgpu_ring r={&a,0x649000,regs};
for(int k=0;k<3;k++){
drop=k==2;rc=k?-ETIMEDOUT:0;n=0;
assert(gfx10_first_ring_perf(&r)==(drop?-EIO:rc));
assert(n==!drop && !held && regs[6]==42 && !regs[7]);
for(int i=0;i<4;i++)assert(regs[i]==9-i);
}
regs[7]=1;assert(gfx10_first_ring_perf(&r)==-EBUSY && !held && !n);
regs[7]=0;regs[4]=0;assert(gfx10_first_ring_perf(&r)==-EINVAL && !held && !n);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['gcc','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('PASS first submission, timeout, selector mismatch, busy monitor, base mismatch, lock and register restoration')
