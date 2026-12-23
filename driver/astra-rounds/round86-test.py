from pathlib import Path
import tempfile,subprocess,re
b=Path(__file__).resolve().parent
amd=Path((b/'round86-build-dir.txt').read_text().strip())/'amd'
src=(amd/'amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static void gfx10_ring86_status('):src.index('static void gfx10_ring80_status(')]
assert 'WREG' not in fn
regs=re.findall(r'RREG32_SOC15\(GC, 0, (mm\w+)\)',fn)
assert len(set(regs))==6
h=(amd/'include/asic_reg/gc/gc_10_1_0_sh_mask.h').read_text()
defs='\n'.join(l for l in h.splitlines() if re.match(r'#define CP_((PFP|CE)_JT_STAT__JT_LOADED|GFX_ERROR__(RB_FETCHER|RDPTR_RPT)_UTCL1_ERROR)',l))
c=r'''
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
struct pci {unsigned device;};
struct amdgpu_device {struct pci *pdev;};
static int prime_queue_trace,prime_ring_trial,reads;
static u32 values[6];
#define RREG32_SOC15(g,b,r) (reads++,values[r])
#define REG_GET_FIELD(v,r,f) (((v)&r##__##f##_MASK)>>r##__##f##__SHIFT)
#define dev_info(dev,...) printf(__VA_ARGS__)
'''+defs+'\nenum {'+','.join(regs)+'};\n'+fn+r'''
int main(void){
 struct pci p={0x13fd};
 struct amdgpu_device a={&p};
 gfx10_ring86_status(&a,"disabled");
 prime_ring_trial=1; gfx10_ring86_status(&a,"no trace");
 prime_queue_trace=1; p.device=0; gfx10_ring86_status(&a,"other");
 assert(!reads); p.device=0x13fd;
 values[0]=0x30001; values[1]=0x10002; values[2]=0x3000000;
 gfx10_ring86_status(&a,"test"); assert(reads==6);
 for (int i=0;i<6;i++) {
  u32 saved=values[i]; values[i]=U32_MAX;
  gfx10_ring86_status(&a,"bad"); values[i]=saved;
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 out=subprocess.check_output([exe],text=True)
 assert out.count('invalid all-ones')==6 and 'loaded=1/2 gfx=0x3000000 rb_l1=1 rptr_l1=1' in out
 print('PASS diagnostic guards, six all-ones cases, JT fields and both UTCL1 error masks')
