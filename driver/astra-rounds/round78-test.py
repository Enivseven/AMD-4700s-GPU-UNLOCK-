from pathlib import Path
import tempfile,subprocess
b=Path(__file__).parent
src=(Path((b/'round78-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static int gfx10_aux_ic_prime('):src.index('static int gfx_v10_0_cp_gfx_load_ce_microcode(')]
c=r'''
#include <stdint.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_device {int unused;};
#define U32_MAX UINT32_MAX
#define IS_ALIGNED(x,a) (!((x)&((a)-1)))
#define lower_32_bits(x) ((u32)(x))
#define upper_32_bits(x) ((u32)((x)>>32))
#define BIT(x) (1U<<(x))
#define dev_info(...)
#define udelay(x)
enum {mmCP_ME_CNTL=3,mmCGTS_TCC_DISABLE,mmGCVM_L2_PROTECTION_FAULT_STATUS};
u32 reg[6]={2,0xa66000,0,0x15000000,0xff00,0},prime_aux_ic=2,n,mode;
#define RREG32(x) reg[x]
#define RREG32_SOC15(a,b,x) reg[x]
#define WREG32(x,y) do{assert(x==0 && (y)==0x12);n++;reg[x]=mode==1?0x22:mode==2?U32_MAX:2;if(mode==3) reg[5]=1;}while(0)
'''+fn+r'''
int run(void){return gfx10_aux_ic_prime(0,"test",0,1,2,0xa66000);}
int main(void){
for(int i=0;i<6;i++){u32 old=reg[i];reg[i]=U32_MAX;assert(run()==-EIO && n==0);reg[i]=old;}
prime_aux_ic=1;assert(run()==0 && n==0);prime_aux_ic=2;
reg[0]=0x22;assert(run()==0 && n==0);reg[0]=2;
assert(run()==-ETIMEDOUT && n==1);
mode=1;assert(run()==0 && n==2);
reg[0]=2;mode=2;assert(run()==-EIO && n==3);
reg[0]=2;mode=3;assert(run()==-EIO && n==4);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['gcc','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('PASS preflight, controls-only, primed, timeout, completion, offline read, new fault')
p=src.index('static int gfx_v10_0_cp_gfx_start(struct amdgpu_device *adev)\n{')
seq=['gfx_v10_0_check_cp_gart(adev)','gfx10_aux_ic_prime(adev, "CE"','gfx10_aux_ic_prime(adev, "ME"','gfx_v10_0_cp_gfx_enable(adev, true)','"before-first"','r = amdgpu_ring_test_ring(ring);','"after-first"','gfx_v10_0_get_csb_size(adev)']
for t in seq:p=src.index(t,p)+len(t)
print('PASS ordering through first scratch')
