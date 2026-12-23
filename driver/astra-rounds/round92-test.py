from pathlib import Path
import tempfile,subprocess,re
b=Path(__file__).resolve().parent
amd=Path((b/'round92-build-dir.txt').read_text().strip())/'amd'
src=(amd/'amdgpu/gfx_v10_0.c').read_text()
fn=(b/'round92-helper.c').read_text()
assert fn in src and fn.count('amdgpu_ring_test_ring(')==1
for banned in ['cp_gfx_resume(', 'kcq_resume(', 'async_gfx_ring_resume(', 'cp_gfx_enable(']:
 assert banned not in fn
regs=sorted(set(re.findall(r'mm[A-Z0-9_]+',fn)))
h=(amd/'include/asic_reg/gc/gc_10_1_0_sh_mask.h').read_text()
defs='\n'.join(l for l in h.splitlines() if re.match(r'#define CP_(MEC_CNTL__MEC_ME[12]_HALT_MASK|CPC_IC_BASE_CNTL__ADDRESS_CLAMP_MASK|HQD_ACTIVE__ACTIVE_MASK|PQ_STATUS__DOORBELL_ENABLE_MASK|HQD_PQ_DOORBELL_CONTROL__DOORBELL_(EN|OFFSET))',l))
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
typedef uint32_t u32;
typedef uint64_t u64;
#define U32_MAX UINT32_MAX
struct funcs {int type,test_ring;};
struct amdgpu_device;
struct amdgpu_ring {
 struct amdgpu_device *adev; struct funcs *funcs;
 struct {int ready;} sched;
 unsigned me,pipe,queue,doorbell_index;
 int ring,mqd_ptr,use_doorbell,wptr_cpu_addr,rptr_cpu_addr;
 u64 gpu_addr,wptr;
};
struct amdgpu_device {
 struct {struct {struct amdgpu_ring ring;} kiq[1];
 struct {int mec_fw_obj; u64 mec_fw_gpu_addr;} mec;
 int mec_fw,mec2_fw,mec_fw_version,mec2_fw_version;
 struct {u32 tcc_disabled_mask;} config;} gfx;
 struct {int load_type;} firmware;
 int enable_mes_kiq,in_suspend; unsigned usec_timeout;
};
#define AMDGPU_RING_TYPE_KIQ 1
#define AMDGPU_FW_LOAD_DIRECT 0
#define prime_ring_trial 1
#define prime_tcc_window 1
#define prime_aux_ic 2
#define prime_rb_mode 0
#define prime_rb_rearm 0
#define prime_rb_avail 0
#define prime_jt_check 0
#define amdgpu_async_gfx_ring 1
#define gfx10_aux_ic_trial(a) 1
#define amdgpu_in_reset(a) 0
#define dev_info(...) ((void)0)
#define dev_err(...) ((void)0)
#define udelay(x) ((void)0)
#define usleep_range(x,y) ((void)0)
#define REG_GET_FIELD(v,r,f) (((v)&r##__##f##_MASK)>>r##__##f##__SHIFT)
''' +defs+'\nenum {'+','.join(regs)+',NR};\n'+r'''
static u32 reg[NR];
static int prime_kiq_both;
static int mode,calls,locked,bank,owner,checks;
#define mutex_lock(m) assert(!locked++)
#define mutex_unlock(m) assert(!bank && locked--==1)
#define nv_grbm_select(a,me,p,q,v) do{assert((a) && locked);bank=(me);}while(0)
#define RREG32_SOC15(g,b,r) reg[r]
static void wr(unsigned r,u32 val){
 if(r==mmCP_HQD_DEQUEUE_REQUEST){
  assert(locked && bank==owner);
  if(val && mode!=5)reg[mmCP_HQD_ACTIVE]=0;
 }else if(r==mmCP_MEC_CNTL){
  assert(val==(prime_kiq_both?0:owner==1?0x10000000:0x40000000));
  if(mode==6)return;
 }else assert(r==mmCGTS_TCC_DISABLE);
 reg[r]=val;
}
#define WREG32_SOC15(g,b,r,v) wr(r,v)
#define gfx_v10_0_cp_gfx_load_microcode(a) (reg[mmCGTS_TCC_DISABLE]=0xff00,0)
#define gfx_v10_0_cp_compute_load_microcode(a) (reg[mmCP_CPC_IC_BASE_CNTL]=0x10,0)
#define gfx10_mec90_check(...) (checks++,mode==1?-EIO:mode==10?-ENODATA:0)
#define gfx10_aux_ic_prime(...) (reg[mmCP_CPC_IC_OP_CNTL]=0x22,mode==2?-ETIMEDOUT:0)
#define gfx10_4700s_tcc_read(a,b) 0xffffff
#define gfx_v10_0_cp_compute_enable(a,v) (reg[mmCP_MEC_CNTL]=0x50000000)
static int gfx_v10_0_kiq_resume(struct amdgpu_device *a){
 reg[mmCP_HQD_ACTIVE]=1; reg[mmCP_HQD_PQ_BASE]=0x1234;
 reg[mmCP_HQD_PQ_DOORBELL_CONTROL]=0x40000010;
 reg[mmCP_PQ_STATUS]=mode==3?0:2;
 return 0;
}
static int amdgpu_ring_test_ring(struct amdgpu_ring *r){
 assert(!locked && !bank && ++calls==1);
 reg[mmSCRATCH_REG0]=mode==4?0xcafedead:0xdeadbeef;
 if(mode==7) reg[mmGCVM_L2_PROTECTION_FAULT_STATUS]=1;
 return mode==4?-ETIMEDOUT:0;
}
''' +fn+r'''
int main(void){
 for(prime_kiq_both=0; prime_kiq_both<=1; prime_kiq_both++) for(owner=1;owner<=2;owner++) for(mode=0;mode<11;mode++){
  struct amdgpu_device a={.usec_timeout=5};
  struct funcs f={1,1};
  struct amdgpu_ring *r=&a.gfx.kiq[0].ring;
  r->adev=&a;r->funcs=&f;r->gpu_addr=0x123400;r->doorbell_index=4;
  r->me=owner;r->ring=r->mqd_ptr=r->use_doorbell=r->wptr_cpu_addr=r->rptr_cpu_addr=1;
  a.gfx.mec_fw=a.gfx.mec2_fw=a.gfx.mec.mec_fw_obj=1;
  for(int j=0;j<NR;j++)reg[j]=0;
  reg[mmCGTS_TCC_DISABLE]=0xffffff00;reg[mmCP_ME_CNTL]=0x15000000;
  reg[mmCP_MEC_CNTL]=0x50000000;
  if(mode==8)reg[mmCP_HQD_ACTIVE]=1;
  if(mode==9)r->sched.ready=1;
  calls=checks=0;
  int rc=gfx10_kiq89_trial(&a);
  assert(rc==(mode==10?-ENODATA:mode==0?-ECANCELED:mode==2||mode==4?-ETIMEDOUT:mode==8?-EBUSY:mode==9?-EINVAL:-EIO));
  assert(calls==(mode==0||mode==4||mode==5||mode==7));
  assert(!locked && !bank && reg[mmCP_MEC_CNTL]==0x50000000);
  assert(reg[mmCGTS_TCC_DISABLE]==(mode==5?0xff00:0xffffff00));
  if(mode==0)assert(checks==(prime_kiq_both?2:owner));
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS 44 KIQ scenarios across MEC1/2: success, JT error, PRIME timeout, doorbell disabled, scratch timeout, stuck dequeue, ignored unhalt, VM fault, occupied queue, scheduler ready, JT mismatch')
