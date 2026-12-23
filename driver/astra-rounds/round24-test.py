from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
i=s.index('/* Measure sustained return')
j=s.index('/* Reverse the saves',i)
# Round 44 added a separate EA snapshot after the late GL2A windows.
j=i+len(s[i:j].split('if (link) {',1)[0])
c=r'''
#include <assert.h>
typedef unsigned int u32;
struct event {u32 select;};
struct group {unsigned instance,num; struct event regs[4]; unsigned long long late[4][4]; u32 late_rb[4][4],late_ch[4];};
static unsigned sel[4][4],idx,frozen,reads,windows;
#define GL2A_PERF_SEL_RTN_CLIENT0 0x2b
#define gfx_v10_0_select_se_sh(a,b,c,d,e) (idx=(d))
#define WREG32(r,v) do {assert(!frozen);sel[idx][r]=(v);}while(0)
#define RREG32(r) sel[idx][r]
#define RREG32_SOC15(a,b,c) (idx%2?0:0x800)
#define gfx10_vm_wait(a,b) do {assert(!idx && !frozen); frozen=1;windows++;}while(0)
#define gfx10_vm_read(a,b,r) (assert(frozen),reads++,sel[idx][(r)->select])
#define gfx10_prime_monitor(a,b) do {assert(frozen && reads==windows*16); frozen=idx=0;}while(0)
int main(void){
 struct group groups[21]={0},*group;
 unsigned n,j,base=0,first_ch=21,first_arb=17;
 for(n=17;n<21;n++){
  group=&groups[n];group->instance=n-17;group->num=4;
  for(j=0;j<4;j++)group->regs[j].select=j;
 }
 for(int k=0;k<4;k++){
 int probe=k!=0,primed=k==1,na=k==2?3:4;
''' + s[i:j]+r'''
 assert(windows==(k==3?4:0));
 }
 for(n=17;n<21;n++)for(j=0;j<4;j++){
  assert(groups[n].late_ch[j]==((n-17)%2?0:0x800));
  for(unsigned t=0;t<4;t++){
   assert(groups[n].late_rb[j][t]==0x2b+j*4+t);
   assert(groups[n].late[j][t]==groups[n].late_rb[j][t]);
  }
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Late windows, 64 samples, CHC views and all skip paths passed')
