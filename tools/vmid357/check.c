/* Compile the same counter code as the kernel with host-side ring stubs. */
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
#include <pthread.h>
#include <string.h>
typedef uint32_t u32;
typedef unsigned long long u64;
struct kernel_param;
struct kernel_param_ops {int (*get)(char *,const struct kernel_param *);};
struct amdgpu_fence_driver { u32 last_seq,*cpu_addr; };
struct amdgpu_ring {struct amdgpu_device *adev; struct amdgpu_fence_driver fence_drv;};
struct pci {int device;};
struct amdgpu_device {struct pci *pdev;struct {struct amdgpu_ring gfx_ring[1],compute_ring[1];} gfx;};
static int allowed,native198_fault;
static bool native180_authorized(void){return allowed;}
#define DEFINE_SPINLOCK(x) pthread_mutex_t x=PTHREAD_MUTEX_INITIALIZER
#define spin_lock_irqsave(l,f) do{(f)=0;assert(!pthread_mutex_lock(l));}while(0)
#define spin_unlock_irqrestore(l,f) do{assert(!(f));assert(!pthread_mutex_unlock(l));}while(0)
#define le32_to_cpu(x) (x)
#define READ_ONCE(x) (x)
#define atomic_read(x) (*(x))
#define PAGE_SIZE 4096
#define scnprintf snprintf
#define MODULE_PARM_DESC(...)
#define module_param_cb(...)
static DEFINE_SPINLOCK(native199_lock);
static unsigned int native341_holds;
#define native199_binding(a) true
#define native198_faulted(a) native198_fault
#include "native357.h"
#include "stats.inc"
int main(void){
 struct pci p={0x13fd};
 struct amdgpu_device dev={.pdev=&p};
 struct amdgpu_ring *g=dev.gfx.gfx_ring,*c=dev.gfx.compute_ring;
 g->adev=c->adev=&dev;
 char b[PAGE_SIZE],frozen[PAGE_SIZE];
 u32 wb=47;
 g->fence_drv.cpu_addr=&wb;
 g->fence_drv.last_seq=47;
 assert(native357_ops.get(b,NULL)==-EACCES);
 allowed=1;
 for(unsigned i=0;i<16;i++){
   struct native357_ib ib={0};
   native357_encode(&ib,(i<<24)|0xf0ffffffU);
   assert(ib.mask==(1U<<i) && ib.encoded==1);
 }
 native357_begin(g,3);
 native357_emit(g,3U<<24);
 native357_begin(g,2);
 native357_emit(g,1U<<24);
 native357_begin(c,1);
 native357_emit(c,0x01800010);
 native357_emit(g,1U<<24);
 native317_precommit(c,1,7,true,6);
 native317_precommit(g,1,48,true,47);
 native317_progress(g);
 native357_fault(&dev,3,0x30113d);
 assert(native357_ops.get(b,NULL)>0 && strstr(b,"frozen=0"));
 native198_fault=1;
 p.device=0x13fe;
 native357_fault(&dev,3,0x30113d);
 assert(native357_ops.get(b,NULL)>0 && strstr(b,"frozen=0"));
 p.device=0x13fd;
 native357_fault(&dev,3,0x30113d);
 assert(native357_ops.get(frozen,NULL)>0);
 assert(!strcmp(frozen,"v=1 frozen=1 irq=3 status=0x30113d gfx=1,1,2,2,2,48,1,47,1,47 compute=1,1,1,1,2,7,1,6,0,0\n"));
 native357_begin(g,2);
 native357_emit(g,1U<<24);
 native357_emit(g,11U<<24);
 native317_precommit(g,1,50,true,49);
 assert(native317_stats.gfx.ib357.mask==0x802);
 native357_fault(&dev,11,0xb0113c);
 assert(native357_ops.get(b,NULL)>0 && !strcmp(b,frozen));
 assert(native317_ops.get(b,NULL)>0 && native341_ops.get(b,NULL)>0);
 allowed=0;
 assert(native357_ops.get(b,NULL)==-EACCES);
 puts("PASS all 16 VMIDs, mixed controls, aborted staging, interleaved rings, access checks, snapshot retention");
}
