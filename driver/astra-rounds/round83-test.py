from pathlib import Path
import tempfile,subprocess
b=Path(__file__).parent
src=(Path((b/'round83-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static void gfx10_ring80_status('):src.index('#undef PRIME_COUNTER')]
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
#define CPF_PERF_SEL_CSF_BUSY_FOR_FETCHING_RING 0x00000004
#define CPF_PERF_SEL_CSF_RTS_MIU_NOT_RTR 0x00000009
#define CPF_PERF_SEL_CSF_STATE_FIFO_NOT_RTR 0x0000000a
#define CPF_PERF_SEL_DYNAMIC_CLOCK_VALID 0x0000000d
#define CPF_PERF_SEL_GFX_UTCL1_STALL_ON_TRANSLATION 0x00000013
#define CPF_PERF_SEL_MIU_BUSY_FOR_OUTSTANDING_TAGS 0x00000008
#define CPF_PERF_SEL_MIU_STALLED_WAITING_RDREQ_FREE 0x00000001
#define CPF_PERF_SEL_REGISTER_CLOCK_VALID 0x0000000e
#define CPF_PERF_SEL_TCIU_STALLED_WAITING_ON_FREE 0x00000002
#define CPF_PERF_SEL_TCIU_STALLED_WAITING_ON_TAGS 0x00000003
#define CPF_PERF_SEL_UTCL2IU_STALL_WAIT_ON_FREE 0x00000011
#define CPF_PERF_SEL_UTCL2IU_STALL_WAIT_ON_TAGS 0x00000012
#define CPG_PERF_SEL_ALWAYS_COUNT 0x00000000
#define CPG_PERF_SEL_CE_STALL_ON_DATA_FROM_ROQ 0x00000029
#define CPG_PERF_SEL_PFP_STALLED_FOR_DATA_FROM_ROQ 0x00000015
#define dev_err(...)
#define mmCP_STAT 4
int prime_fetch_detail=1,waits;
#define GC_HWIP 0
#define mmCP_PERFMON_CNTL_BASE_IDX 0
#define IS_ALIGNED(x,a) (!((x)&((a)-1)))
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*x))
#define U32_MAX UINT32_MAX
#define dev_info(...)
#define gfx10_ring83_status(...)
#define mutex_lock(x) assert(!held++)
#define mutex_unlock(x) assert(held--==1)
#define RREG32(x) mock_mmio[x]
#define WREG32(x,y) do{if(!drop || (y)!=21) mock_mmio[x]=y;}while(0)
#define RREG32_SOC15(a,b,x) mock_mmio[x]
#define WREG32_SOC15(a,b,x,v) mock_mmio[x]=v
#define gfx_v10_0_select_se_sh(...) mock_mmio[6]=0
#define gfx10_prime_monitor(a,v) do {assert(held);mock_mmio[6]=0;mock_mmio[7]=v;}while(0)
#define gfx10_vm_wait(a,v) do{assert(held);waits++;}while(0)
#define gfx10_vm_read(a,b,c) 123
u32 mock_mmio[]={9,8,7,6,0x6490,0,42,0};
int held,n,drop,rc;
int amdgpu_ring_test_ring(struct amdgpu_ring *r){assert(!held && mock_mmio[6]==42 && mock_mmio[7]==1 && mock_mmio[0]==4 && mock_mmio[1]==9 && mock_mmio[2]==21 && mock_mmio[3]==0);n++;return rc;}
'''+fn+r'''
int main(void){
struct amdgpu_device a={0};struct amdgpu_ring r={&a,0x649000,mock_mmio};
for(int k=0;k<3;k++){
waits=0;drop=k==2;rc=k?-ETIMEDOUT:0;n=0;
assert(gfx10_first_ring_perf(&r)==(drop?-EIO:rc));
assert(waits==(k==0?2:k==1?8:1));assert(n==!drop && !held && mock_mmio[6]==42 && !mock_mmio[7]);
for(int i=0;i<4;i++)assert(mock_mmio[i]==9-i);
}
mock_mmio[7]=1;assert(gfx10_first_ring_perf(&r)==-EBUSY && !held && !n);
mock_mmio[7]=0;mock_mmio[4]=0;assert(gfx10_first_ring_perf(&r)==-EINVAL && !held && !n);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['gcc','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('PASS 6 late windows only on timeout, first submission, timeout, selector mismatch, busy monitor, base mismatch, lock and register restoration')
