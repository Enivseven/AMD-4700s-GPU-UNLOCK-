from pathlib import Path
import sys
s=Path('gfx_v10_0.c').read_text()
c='''#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include "../include/asic_reg/gc/gc_10_1_0_offset.h"
#include "../include/asic_reg/gc/gc_10_1_0_sh_mask.h"
typedef uint32_t u32;
typedef unsigned long long u64;
#define module_param_named(...)
#define MODULE_PARM_DESC(...)
#define PRIME_COUNTER(block, event_id) { mm##block##_SELECT, mm##block##_LO, mm##block##_HI, event_id }
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*x))
#define RREG32(x) r[x]
#define RREG32_SOC15(g,i,x) r[x]
#define WREG32(x,v) (r[x]=(v))
#define WREG32_SOC15(g,i,x,v) do {assert((x)!=mmCP_PFP_IC_OP_CNTL); r[x]=(v); if((x)==mmCP_PERFMON_CNTL && !(v)) reset_counts();}while(0)
#define udelay(n) tick()
#define CPG_PERF_SEL_ALWAYS_COUNT 0
#define UTCL1_PERF_SEL_NONE 0x00000000
#define UTCL1_PERF_SEL_REQS 0x00000001
#define UTCL1_PERF_SEL_HITS 0x00000002
#define UTCL1_PERF_SEL_MISSES 0x00000003
#define UTCL1_PERF_SEL_BYPASS_REQS 0x00000004
#define UTCL1_PERF_SEL_HIT_INV_FILTER_REQS 0x00000005
#define UTCL1_PERF_SEL_NUM_SMALLK_PAGES 0x00000006
#define UTCL1_PERF_SEL_NUM_BIGK_PAGES 0x00000007
#define UTCL1_PERF_SEL_TOTAL_UTCL2_REQS 0x00000008
#define UTCL1_PERF_SEL_OUTSTANDING_UTCL2_REQS_ACCUM 0x00000009
#define UTCL1_PERF_SEL_STALL_ON_UTCL2_CREDITS 0x0000000a
#define UTCL1_PERF_SEL_STALL_MH_OFIFO_FULL 0x0000000b
#define UTCL1_PERF_SEL_STALL_MH_CAM_FULL 0x0000000c
#define UTCL1_PERF_SEL_NONRANGE_INV_REQS 0x0000000d
#define UTCL1_PERF_SEL_RANGE_INV_REQS 0x0000000e
#define GCR_PERF_SEL_NONE 0
#define REG_GET_FIELD(v,m,f) (((v)&m##__##f##_MASK)>>m##__##f##__SHIFT)
#define dev_info(dev,...) printf(__VA_ARGS__)
#define CONFIG_X86_64 1
#define AMD_IS_APU 1
#define amdgpu_passthrough(a) 0
#define AMDGPU_GFXHUB(x) 0
#define wmb() (barriers++)
#define CP_PERFMON_STATE_DISABLE_AND_RESET 0
#define CP_PERFMON_STATE_START_COUNTING 1
#define CP_PERFMON_STATE_STOP_COUNTING 2
#define GCR_PERF_SEL_UTCL2_REQ 0x59
#define GCR_PERF_SEL_UTCL2_RET 0x5a
#define GRBM_PERF_SEL_COUNT 0
#define GRBM_PERF_SEL_UTCL2_BUSY 0x22
u32 r[65536],barriers,flush,hdp;
static void reset_counts(void) {
 r[mmGCVML2_PERFCOUNTER2_0_LO]=r[mmGCVML2_PERFCOUNTER2_1_LO]=0;
 r[mmGCVML2_PERFCOUNTER2_1_HI]=0;
 r[mmGRBM_PERFCOUNTER0_LO]=r[mmGRBM_PERFCOUNTER1_LO]=r[mmCPG_PERFCOUNTER0_LO]=0;
}
static void tick(void) {
 assert(r[mmCP_PERFMON_CNTL]==1);
 if(!r[mmGCVML2_PERFCOUNTER2_0_SELECT])r[mmGCVML2_PERFCOUNTER2_0_LO]++;
 if(!r[mmGCVML2_PERFCOUNTER2_1_SELECT])r[mmGCVML2_PERFCOUNTER2_1_LO]++;
 r[mmGRBM_PERFCOUNTER0_LO]++;
 if(!r[mmGRBM_PERFCOUNTER1_SELECT])r[mmGRBM_PERFCOUNTER1_LO]++;
 if(!r[mmCPG_PERFCOUNTER0_SELECT])r[mmCPG_PERFCOUNTER0_LO]++;
}
struct amdgpu_device;
struct funcs {void (*flush_gpu_tlb)(struct amdgpu_device *,u32,u32,u32);};
struct amdgpu_device {u32 flags; struct {struct {u64 pfp_fw_gpu_addr;} pfp;} gfx; struct {u64 gart_start,gart_end; struct {bool connected_to_cpu;} xgmi; struct funcs *gmc_funcs;} gmc;};
static void amdgpu_device_flush_hdp(struct amdgpu_device *a,void *arg){assert(barriers);hdp++;}
static void inv(struct amdgpu_device *a,u32 id,u32 hub,u32 type){
 assert(!id && !type && !hub && barriers && r[mmCP_PERFMON_CNTL]==1);
 amdgpu_device_flush_hdp(a,NULL);flush++;r[mmGCVM_INVALIDATE_ENG17_ACK]=0x10001;
 r[mmGCVML2_PERFCOUNTER2_0_LO]=1;
}
struct gfx10_prime_counter {u32 select,lo,hi,event;};
'''
c+=s[s.index('static unsigned int prime_vm_mode;'):s.index('/* Named read-only snapshot')]
c+='''
int main(void){
 struct funcs f={inv};
 struct amdgpu_device a={.flags=1,.gmc.gmc_funcs=&f};
 for(prime_vm_mode=1; prime_vm_mode<=3; prime_vm_mode++) {
  struct gfx10_vm_probe p={0};
  barriers=flush=hdp=0;reset_counts();
  r[mmCPG_PERFCOUNTER0_SELECT]=0x41;
  r[mmCHC_STATUS]=0; r[mmGCVM_CONTEXT0_CNTL]=0x7ffe01;
  prime_utcl1_pair=prime_vm_mode-1;
  r[mmUTCL1_PERFCOUNTER0_SELECT]=11;r[mmUTCL1_PERFCOUNTER1_SELECT]=12;
  gfx10_vm_prepare(&a,0,&p);
  assert(p.l1_saved[0]==11 && p.l1_saved[1]==12);
  assert(p.l1_rb[0]==gfx10_l1_events[prime_utcl1_pair][0] && p.l1_rb[1]==gfx10_l1_events[prime_utcl1_pair][1]);
  assert(!r[mmCP_PERFMON_CNTL] && p.sel[0]==90 && !p.sel[1] && p.hdp_skip);
  assert(hdp==(prime_vm_mode>=2) && flush==(prime_vm_mode==3) && barriers==hdp);
  assert(p.counts[0][0]==flush);
  assert(p.cpg_control==1000 && r[mmCPG_PERFCOUNTER0_SELECT]==0x41);
  for(unsigned k=0;k<4;k++)assert(p.control[k]==1000 && !p.ctl_rb[k]);
  r[mmUTCL1_PERFCOUNTER0_LO]=9;r[mmUTCL1_PERFCOUNTER1_HI]=1;
  gfx10_vm_wait(&a,50000);gfx10_vm_sample(&a,0,&p,1);
  assert(p.l1[1][0]==9 && p.l1[1][1]==4294967296ULL);
  assert(!p.counts[1][0] && p.counts[1][1]==50000 && p.counts[1][4]==50000 && !p.counts[1][5]);
  reset_counts();r[mmGRBM_STATUS2]=0x48000;r[mmCHC_STATUS]=0x800;
  r[mmGCVML2_PERFCOUNTER2_1_HI]=2;r[mmGCVML2_PERFCOUNTER2_1_LO]=7;
  gfx10_vm_sample(&a,0,&p,2);assert(p.counts[2][1]==8589934599ULL);
  assert(!p.chc[2] && p.chc[3]==0x800);
  gfx10_vm_report(&a,&p);
 }
 prime_vm_event0=0;prime_vm_event1=90;prime_vm_mode=1;
 struct gfx10_vm_probe q={0}; reset_counts();gfx10_vm_prepare(&a,0,&q);
 gfx10_vm_wait(&a,50000);gfx10_vm_sample(&a,0,&q,1);
 assert(q.counts[1][0]==50000 && !q.counts[1][1]);
}
'''
import tempfile,subprocess
body=s[s.index('static void gfx_v10_0_prime_4700s('):s.index('#undef PRIME_COUNTER')]
assert body.count('PRIME_ICACHE, 1')==1
assert body.index('gfx10_vm_wait(adev, timeout)') < body.index('gfx10_vm_sample(adev, base, &vm, 1)') < body.index('CP_PERFMON_STATE_DISABLE_AND_RESET',body.index('gfx10_vm_wait(adev, timeout)')) < body.index('PRIME_ICACHE, 1') < body.index('gfx10_vm_sample(adev, base, &vm, 2)')
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
