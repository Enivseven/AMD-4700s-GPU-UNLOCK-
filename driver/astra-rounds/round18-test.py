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

struct pci {int vendor;};
struct amdgpu_device {struct pci *pdev; int apu_flags;
struct {struct {struct {struct {int ready;} sched;} ring;} kiq[1];} gfx;
struct {uint64_t vram_start,vram_end;} gmc;};
static int prime_gus_observe,prime_tcc_trial,prime_gl2_mode=1,prime_vm_mode=1,prime_local_fw=1;
static u32 regs[65536],waits,flip;
#define usleep_range(a,b) do { if (++waits==flip) regs[mmGRBM_STATUS3]^=0x10000000; } while (0)
'''
c+=s[s.index('static int gfx10_4700s_gus_observe('):s.index('static int gfx_v10_0_hw_init(struct amdgpu_ip_block *ip_block)\n{')]
c+='''
int main(void){
 struct pci p={0x1002};struct amdgpu_device a={.pdev=&p,.apu_flags=1,.gmc={0x460000000ULL,0x46fffffffULL}};
 assert(!gfx10_4700s_gus_observe(&a)&&!waits);
 prime_gus_observe=1;
 assert(gfx10_4700s_gus_observe(&a)==-EIO);
 regs[mmGUS_SDP_ENABLE]=1;regs[mmGUS_SDP_CREDITS]=0x3f3fff;regs[mmGUS_ERR_STATUS]=0x300;
 for(int i=0;i<4;i++){waits=0;regs[mmGRBM_STATUS3]=i<<28;
 assert(gfx10_4700s_gus_observe(&a)==(i<2?0:-EIO));assert(waits==(i<2?50:0));}
 regs[mmGRBM_STATUS3]=0;flip=50;waits=0;assert(gfx10_4700s_gus_observe(&a)==-EIO&&waits==50);
 regs[mmGUS_ERR_STATUS]=0x700;assert(gfx10_4700s_gus_observe(&a)==-EIO);
 prime_vm_mode=2;assert(gfx10_4700s_gus_observe(&a)==-EINVAL);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Round 18 observation tests passed')
