from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
#include "../include/asic_reg/gc/gc_10_1_0_offset.h"
#include "../include/asic_reg/gc/gc_10_1_0_sh_mask.h"
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define AMD_APU_IS_CYAN_SKILLFISH2 1
#define amdgpu_sriov_vf(a) 0
#define amdgpu_passthrough(a) 0
#define gfx10_4700s_tcc_profile(a) 1
#define dev_info(...)
#define dev_err(...)
#define udelay(x) waits++
#define REG_SET_FIELD(v,r,f,n) (((v)&~r##__##f##_MASK)|((n)<<r##__##f##__SHIFT))
#define RREG32_SOC15(g,i,r) regs[r]
#define WREG32_SOC15(g,i,r,v) wr(r,v)
struct pci {int vendor;};
struct amdgpu_device {struct pci *pdev; int apu_flags;
struct {struct {struct {struct {int ready;} sched;} ring;} kiq[1];} gfx;
struct {uint64_t vram_start,vram_end;} gmc;};
static int prime_gus_trial,prime_tcc_trial,prime_gl2_mode=1,prime_vm_mode=1,prime_local_fw=1;
static u32 regs[65536],writes,waits,fail;
static void wr(u32 r,u32 val){
 writes++;
 if(writes==1){assert(r==mmGUS_SDP_CREDITS && val==0x3f3fff);if(fail==1)return;}
 else {assert(writes==2 && r==mmGUS_SDP_ENABLE && val==1);if(fail==2)return;
 if(fail==3)regs[mmGUS_ERR_STATUS]=0x700;
 if(fail!=4)regs[mmGRBM_STATUS3]=0;}
 regs[r]=val;
}
static void init(void){
 memset(regs,0,sizeof(regs));writes=waits=0;
 regs[mmGUS_SDP_CREDITS]=0x100ff;regs[mmGRBM_STATUS2]=0x118008;
 regs[mmGRBM_STATUS3]=0x30000000;regs[mmGUS_ERR_STATUS]=0x300;
 regs[mmGUS_MISC]=0x3c07;regs[mmGUS_MISC2]=0x17fe;regs[mmGUS_SDP_REQ_CNTL]=0x1f;
 regs[mmGUS_SDP_TAG_RESERVE0]=0x07070000;regs[mmGUS_SDP_TAG_RESERVE1]=0x707;
 regs[mmGUS_SDP_VCC_RESERVE0]=0x02041000;regs[mmGUS_SDP_VCC_RESERVE1]=2;
 regs[mmGUS_SDP_VCD_RESERVE0]=0x02040000;regs[mmGUS_SDP_VCD_RESERVE1]=2;
}
'''
c+=s[s.index('static int gfx10_4700s_gus_trial('):s.index('static int gfx_v10_0_hw_init(struct amdgpu_ip_block *ip_block)\n{')]
c+='''
int main(void){
 struct pci p={0x1002};struct amdgpu_device a={.pdev=&p,.apu_flags=1,.gmc={0x460000000ULL,0x46fffffffULL}};
 init();assert(!gfx10_4700s_gus_trial(&a)&&!writes);
 prime_gus_trial=1;prime_vm_mode=2;assert(gfx10_4700s_gus_trial(&a)==-EINVAL&&!writes);prime_vm_mode=1;
 init();regs[mmGUS_SDP_ENABLE]=1;assert(gfx10_4700s_gus_trial(&a)==-EBUSY&&!writes);
 init();regs[mmGRBM_STATUS3]=~0u;assert(gfx10_4700s_gus_trial(&a)==-EBUSY&&!writes);
 init();regs[mmGUS_SDP_TAG_RESERVE1]=0;assert(gfx10_4700s_gus_trial(&a)==-EBUSY&&!writes);
 init();assert(!gfx10_4700s_gus_trial(&a)&&writes==2&&!waits);
 for(fail=1;fail<=4;fail++){init();int r=gfx10_4700s_gus_trial(&a);
 assert(r==(fail==4?-ETIMEDOUT:-EIO));assert(writes==(fail==1?1:2));assert(waits<=100);}
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Off, unsupported mode, already enabled, disconnected, reserve mismatch, ordered success, lost writes, error and timeout passed.')
