from pathlib import Path
import tempfile, subprocess
s=Path("gfx_v10_0.c").read_text().split("static int gfx10_4700s_tcc_bit_test",1)[1].split("\n}",1)[0]
c="""
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
typedef unsigned u32;
struct amdgpu_device {struct {struct {int max_texture_channel_caches; unsigned tcc_disabled_mask;} config;struct {struct {struct {bool ready;} sched;} ring;} kiq[1];} gfx; struct pci {unsigned vendor;} *pdev;};
#define gfx10_4700s_tcc_profile(a) 1
#define amdgpu_sriov_vf(a) 0
#define amdgpu_passthrough(a) 0
#define CGTS_TCC_DISABLE__TCC_DISABLE_MASK 0xffff0000u
int prime_tcc_window=1, runs;
#define BIT(n) (1ul<<(n))
#define CGTS_TCC_DISABLE__TCC_DISABLE__SHIFT 16
#define dev_info(...)
#define dev_err(...)
#define udelay(...)
#define usleep_range(...)
unsigned prime_ring_trial,ic_op=0x22,prc;
#define U32_MAX (~0u)
#define CP_PFP_IC_OP_CNTL__ICACHE_PRIMED_MASK 0x20
enum {mmCGTS_TCC_DISABLE,mmCGTS_USER_TCC_DISABLE,mmCP_STAT,mmCP_ME_CNTL,mmGRBM_STATUS2,mmGRBM_STATUS3,mmCP_PFP_IC_OP_CNTL};
#define atom75_enabled() 1
#define atom74_sample(...)
#define RREG32(x) 1
unsigned r[7]={0xffffff00,0,0,0x15000000},n,mode;
int prime_map_observe=0, prime_gus_observe=0, prime_tcc_trial, prime_gl2_mode=0;
#define RREG32_SOC15(a,b,i) r[i]
#define WREG32_SOC15(a,b,i,v) do {assert(i==0 && n<2 && (v)==(n?0xffffff00:0xff00)); if(mode==1 || (mode==2&&!n)) r[i]=v; n++;}while(0)
static unsigned gfx10_4700s_tcc_read(struct amdgpu_device*a,bool b){return r[0]==0xffffff00?0xffffff:0;}
static int gfx_v10_0_prime_4700s(struct amdgpu_device*a,unsigned timeout){assert(r[0]==0xff00 && n==1);runs++;return prc ? -ECANCELED : -ETIMEDOUT;}
static int gfx10_4700s_tcc_bit_test"""+s+"""
}
int main(void){
struct pci p={0x1002};struct amdgpu_device a={.pdev=&p};a.gfx.config.max_texture_channel_caches=16;
for(int i=0;i<4;i++){r[i]^=1;assert(gfx10_4700s_tcc_bit_test(&a,50000)==-EBUSY && !n);r[i]^=1;}
prime_tcc_trial=1;assert(gfx10_4700s_tcc_bit_test(&a,50000)==-EINVAL && !n);prime_tcc_trial=0;
mode=1;r[4]=1<<20;assert(gfx10_4700s_tcc_bit_test(&a,50000)==-EIO && !runs && r[0]==0xffffff00);r[4]=0;
for(mode=0;mode<3;mode++){n=runs=0;assert(gfx10_4700s_tcc_bit_test(&a,50000)==(mode==1?-ETIMEDOUT:-EIO));assert(n==2 && runs==(mode!=0));}
r[0]=0xffffff00;mode=1;prc=prime_ring_trial=1;for(int k=0;k<3;k++){r[6]=k==0?2:k==1?~0u:0x22;n=runs=0;assert(gfx10_4700s_tcc_bit_test(&a,50000)==(k==2?0:-ECANCELED));assert(runs==1 && n==(k==2?1:2));assert(r[0]==(k==2?0xff00:0xffffff00));}
}
"""
with tempfile.TemporaryDirectory() as t:
 subprocess.run(['gcc','-x','c','-','-o',t+'/test'],input=c,text=True,check=True)
 subprocess.run([t+'/test'],check=True)
print('TCC preconditions, ignored write, successful restoration and failed restoration passed')
