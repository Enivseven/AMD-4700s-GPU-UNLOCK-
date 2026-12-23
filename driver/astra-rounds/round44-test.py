from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
a=s.index('struct gfx10_ea_link {')
b=s.index('/* Called with grbm_idx_mutex held and view 0',a)
c=s.index('static void gfx10_ea_link_sample')
d=s.index('static void gfx10_ea_link_report',c)
sample=s[c:d]
assert 'WREG' not in sample and 'dev_info' not in sample
order=['gfx10_ea_link_sample(adev, link, 0);','gfx10_ea_link_sample(adev, link, 1);','gfx10_prime_monitor(adev, CP_PERFMON_STATE_START_COUNTING);','CP_PFP_IC_OP_CNTL, PRIME_ICACHE, 1','CP_PERFMON_STATE_STOP_COUNTING','gfx10_ea_link_sample(adev, link, 2);','gfx10_ea_scan(adev, base, ea, 1);','gfx10_ea_link_sample(adev, link, 3);','mutex_unlock(&adev->grbm_idx_mutex);','gfx10_ea_link_report(adev, link);']
pos=d
for term in order: pos=s.index(term,pos)+len(term)
src="""
#include <stdint.h>
#include <assert.h>
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_device {int dummy;};
enum {mmGRBM_STATUS2,mmGCEA_SDP_CREDITS,mmGCEA_ERR_STATUS,mmGCEA_SDP_ENABLE};
unsigned view,reads,ticks;
#define RREG32_SOC15(a,b,reg) (reads++,view*100+(reg))
#define gfx_v10_0_select_se_sh(a,b,c,i,d) do {assert((i)<16);view=(i);} while(0)
#define ktime_get_ns() (++ticks)
"""+s[a:b]+sample+"""
int main(void){
 struct gfx10_ea_link ea={0};
 for(unsigned p=0;p<4;p++){
  gfx10_ea_link_sample(0,&ea,p);
  assert(!view && ea.link[p].start_ns<ea.link[p].end_ns);
  for(unsigned i=0;i<16;i++){
   assert(ea.link[p].credit[i]==100*i+1);
   assert(ea.link[p].err[i]==100*i+2);
   assert(ea.link[p].en[i]==100*i+3);
  }
 }
 assert(reads==196);
}
"""
with tempfile.TemporaryDirectory() as t:
 subprocess.run(['gcc','-x','c','-','-o',t+'/test'],input=src,text=True,check=True)
 subprocess.run([t+'/test'],check=True)
print('4 phases, 16 views, 196 reads, order and view restoration passed')
