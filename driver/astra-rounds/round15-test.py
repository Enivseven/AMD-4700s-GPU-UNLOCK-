from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
a=s.index('		if (first_ch < num) {')
z=s.index('\n		gfx_v10_0_select_se_sh(adev, 0, 0, 0, 0);',a)
c=r'''
#include <assert.h>
#include <stdint.h>
#include "../include/asic_reg/gc/gc_10_1_0_offset.h"
typedef uint32_t u32;
struct group {u32 instance, tag_rb,sel_rb[4];};
#define CHC_PERF_SEL_TA_CHC_ADDR_STARVE_CYCLES 3
#define CHC_PERF_SEL_CYCLE 5
#define gfx_v10_0_select_se_sh(a,b,c,inst,e) (idx=(inst)&mask)
#define WREG32(r,v) do{assert((r)==mmCHC_PERFCOUNTER3_SELECT); bank[idx]=(v);}while(0)
#define RREG32(r) bank[idx]
int main(void){
 for (int mask=0;mask<=3;mask++){
  struct group groups[6]={0}, *group;
  u32 n,first_ch=1,num=6,base=0,idx=0,bank[4]={0};
  for(n=2;n<6;n++)groups[n].instance=n-2;
'''+s[a:z]+'''
  for(n=2;n<6;n++){
   u32 last=0;
   for(u32 j=0;j<4;j++) if((j&mask)==((n-2)&mask))last=j;
   assert(groups[n].tag_rb==3+last);
   assert(groups[n].sel_rb[3]==5);
  }
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Independent, fully aliased and two paired bank models passed. All selectors returned to CYCLE.')
