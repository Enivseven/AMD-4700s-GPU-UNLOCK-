from pathlib import Path
import tempfile,subprocess,re
b=Path(__file__).resolve().parent
amd=Path((b/'round88-build-dir.txt').read_text().strip())/'amd'
src=(amd/'amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static u32 gfx10_rb88_cntl('):src.index('static int gfx_v10_0_cp_gfx_resume(struct amdgpu_device *adev)\n{')]
body=src[src.index('static int gfx_v10_0_cp_gfx_resume(struct amdgpu_device *adev)\n{'):]
guard=body[body.index('\tif (avail) {'):body.index('\trb_addr = ring->gpu_addr >> 8;')]
assert body.index('gfx10_rb84_prepare(adev)')<body.index('gfx10_rb88_cntl(tmp)')<body.index('mmCP_RB0_CNTL, tmp')<body.index(guard)<body.index('mmCP_RB_ACTIVE, 1')
h=(amd/'include/asic_reg/gc/gc_10_1_0_sh_mask.h').read_text()
defs='\n'.join(l for l in h.splitlines() if re.match(r'#define CP_(RB0_CNTL__MIN_(IB_)?AVAILSZ|PWR_CNTL__GFX_CLK_HALT_ME0_PIPE0_MASK)',l))
c=r'''
#include <stdint.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
#define REG_SET_FIELD(v,r,f,x) (((v)&~r##__##f##_MASK)|((x)<<r##__##f##__SHIFT))
enum {mmCP_RB0_CNTL,mmCP_GFX_HQD_CNTL,mmCP_PWR_CNTL,mmCP_ME_CNTL,mmCP_STAT};
static u32 regs[]={0xa0080a,0xa0080a,0,0x15000000,0};
static int unlocked, reads;
#define RREG32_SOC15(g,b,r) (reads++,regs[r])
#define mutex_unlock(m) unlocked++
#define dev_info(...) ((void)0)
''' +defs+'\n'+fn+'static int guard(int avail,u32 tmp){\n'+guard+r'''
return 0;}
int main(void){
 assert(gfx10_rb88_cntl(0x80a)==0xa0080a);
 for(u32 j=0;j<65536;j++){
  u32 x=j*65537U;
  assert(gfx10_rb88_cntl(x)==((x&~0xf00000U)|0xa00000U));
 }
 assert(!guard(0,0x80a)&&!reads);
 assert(!guard(1,0xa0080a)&&!unlocked);
 for(int j=0;j<5;j++){
  u32 old=regs[j];
  regs[j]=~0U;
  assert(guard(1,0xa0080a)==-EIO && unlocked==j+1);
  regs[j]=old;
 }
 regs[2]=1;
 assert(guard(1,0xa0080a)==-EIO && unlocked==6);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS 65536 field checks, opt-out, ordering, matching controls, five invalid registers and halted clock')
