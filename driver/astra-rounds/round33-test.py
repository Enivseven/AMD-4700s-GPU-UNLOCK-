from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
c=r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_device {int dummy;};
struct gfx10_prime_counter {u32 select;};
static struct gfx10_prime_counter gfx10_vm_regs[6];
static u32 idx,sel[16],frozen,reads;
#define BIT(x) (1u<<(x))
#define PRIME_COUNTER(a,b) {0x3a00}
#define gfx_v10_0_select_se_sh(a,b,c,d,e) idx=(d)
#define WREG32(r,v) do {assert(!frozen && (r)==0x3a00 && idx<16);sel[idx]=(v);}while(0)
#define RREG32(r) sel[idx]
#define gfx10_vm_wait(a,t) do {assert(!idx&&!frozen);frozen=1;}while(0)
#define gfx10_prime_monitor(a,v) do {assert(!idx&&frozen);frozen=0;}while(0)
static u64 gfx10_vm_read(struct amdgpu_device *a,u32 b,const struct gfx10_prime_counter *r){
 assert(frozen);reads++;return r==&gfx10_vm_regs[4]?100000:((u64)sel[idx]<<32)|idx;
}
'''
c+=s[s.index('struct gfx10_ea_probe {'):s.index('static void gfx10_ea_report(')]
c+="""
int main(void){
 struct amdgpu_device a={0};
 for(int phases=1;phases<=2;phases++){
 struct gfx10_ea_probe ea={0};reads=0;
 for(int i=0;i<16;i++)sel[i]=100+i;
 for(int p=0;p<phases;p++){
 gfx10_ea_scan(&a,0,&ea,p);
 for(int e=0;e<89;e++){
  assert(ea.ref[p][e]==100000);
  for(int i=0;i<16;i++)assert(ea.samples[p][e][i]==(((u64)e<<32)|i));
 }
 }
 assert(reads==phases*89*17);
 gfx10_ea_restore(&a,0,&ea);
 assert(!ea.mismatch&&!ea.restore_bad&&!idx&&!frozen);
 for(int i=0;i<16;i++)assert(sel[i]==100+i);
 }
}
"""
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('EA success and timeout paths, 89 selectors, 16 views, 64-bit counts and restoration passed')
