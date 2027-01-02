from pathlib import Path as P
import subprocess as sp,tempfile
src=P(P('build-dir.txt').read_text().strip())/'amd/amdgpu'
def function(file,signature):
 s=(src/file).read_text()
 i=s.index(signature)
 return s[i:s.index('\n}',i)+2]
c=r'''
#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
#define HZ 1000
#define AMDGPU_FENCE_JIFFIES_TIMEOUT 500
#define READ_ONCE(x) (x)
#define le32_to_cpu(x) (x)
#define atomic_read(x) (*(x))
#define time_after_eq(a,b) ((long)((a)-(b))>=0)
#define dev_err(...)
#define dev_info(...)
#define U32_MAX UINT32_MAX
#define AMDGPU_GFXHUB(x) 0
#define RREG32_SOC15_IP(gc,reg) regs[(reg)-1]
struct native471_counts {bool watching; u32 last_done;unsigned long since;} history;
struct amdgpu_vmhub {u32 vm_cntx_cntl_vm_fault,ctx_distance,vm_context0_cntl;};
struct amdgpu_device {struct amdgpu_vmhub vmhub[1]; struct {int vm_fault;} gmc;};
struct amdgpu_fence_driver {u32 last_seq,sync_seq,*cpu_addr;unsigned long fallback_timer;};
struct amdgpu_ring {struct amdgpu_device *adev;struct amdgpu_fence_driver fence_drv;struct {bool ready;} sched;};
unsigned long jiffies;
u32 regs[4]={0,7,7,7};
int stopped,active=1,tracked=1,refs;
#define amdgpu_irq_enabled(a,b,c) refs
#define amdgpu_irq_get(a,b,c) (refs++,0)
#define amdgpu_irq_put(a,b,c) refs--
#define native471_ring(x) (tracked?&history:0)
#define compute122_active(x) active
#define native198_faulted(x) stopped
#define native213_unrecovered(x,y) stopped++
#define timer_reduce(t,x) (*(t)=(x))
'''
c+=function('amdgpu_drv.c','void native474_recheck(')+'\n'+function('gfx_v10_0.c','static int gfx10_native474_faults(')
c+=r'''
int main(void){
 struct amdgpu_device dev={.vmhub={{7,1,1}}};
 u32 wb=9;
 struct amdgpu_ring q={&dev,{9,10,&wb,0},{true}};
 #define tick(t) do{jiffies=t;q.fence_drv.fallback_timer=0;native474_recheck(&q);}while(0)
 tracked=0;tick(0);assert(!q.fence_drv.fallback_timer);
 tracked=1;active=0;tick(0);assert(!q.fence_drv.fallback_timer);
 active=1;tick(100);assert(q.fence_drv.fallback_timer==600);
 tick(5099);assert(!stopped);
 wb=10;tick(5100);assert(!stopped && q.fence_drv.fallback_timer);
 q.fence_drv.last_seq=10;tick(5600);assert(!q.fence_drv.fallback_timer);
 q.fence_drv.sync_seq=12;tick(7000);
 wb=q.fence_drv.last_seq=11;tick(11999);tick(12000);assert(!stopped);
 tick(16999);assert(stopped==1 && !q.fence_drv.fallback_timer);
 tick(17500);assert(stopped==1 && !q.fence_drv.fallback_timer);
 for(int i=1;i<=3;i++){
  regs[i]=3;assert(gfx10_native474_faults(&dev)==-EIO && !refs);
  regs[i]=U32_MAX;assert(gfx10_native474_faults(&dev)==-EIO && !refs);
  regs[i]=7;
 }
 assert(!gfx10_native474_faults(&dev) && refs==1);
 assert(gfx10_native474_faults(&dev)==-EINVAL && refs==1);
}
'''
with tempfile.TemporaryDirectory() as t:
 exe=t+'/test'
 sp.run(['cc','-std=gnu11','-Wall','-Werror','-x','c','-o',exe,'-'],input=c,text=True,check=True)
 sp.run([exe],check=True)
print('PASS extracted C callback and mask tests with simulated time, writeback and IRQ state')
