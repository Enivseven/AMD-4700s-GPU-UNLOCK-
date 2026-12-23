from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
i=s.index('/* Distinguish aliased selector')
j=s.index('/* While stopped, mark SELECT3',i)
c=r'''
#include <assert.h>
typedef unsigned int u32;
struct event {u32 select,event;};
struct group {unsigned instance,num,tag_rb; struct event regs[4]; unsigned long long cycles[4]; u32 sel_rb[4];};
static unsigned sel[16][8],idx,frozen,reads;
#define GL2C_PERF_SEL_CYCLE 1
#define GL2A_PERF_SEL_CYCLE 1
#define gfx_v10_0_select_se_sh(a,b,c,d,e) (idx=(d))
#define WREG32(r,v) do {assert(!frozen);sel[idx][r]=(v);}while(0)
#define RREG32(r) sel[idx][r]
#define gfx10_vm_wait(a,b) do {assert(!idx); frozen=1;}while(0)
#define gfx10_vm_read(a,b,r) (assert(frozen && sel[idx][(r)->select]==1),reads++,idx?0:1000)
#define gfx10_prime_monitor(a,b) do {assert(frozen && !idx && reads==80); frozen=0;}while(0)
int main(void){
 struct group groups[21]={0},*group;
 unsigned n,j,base=0,first_ch=21,first_arb=17;
 for(n=1;n<21;n++){
  group=&groups[n];group->instance=n<17?n-1:n-17;group->num=4;
  for(j=0;j<4;j++)group->regs[j]=(struct event){j+(n<17?0:4),j+3};
 }
 {
''' + s[i:j]+r'''
 for(n=1;n<21;n++)for(j=0;j<4;j++){
  assert(groups[n].tag_rb==3+groups[n].instance);
  assert(groups[n].cycles[j]==(groups[n].instance?0:1000));
  assert(groups[n].sel_rb[j]==j+3);
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('80 control slots, frozen reads, reset ordering and event readback passed')
