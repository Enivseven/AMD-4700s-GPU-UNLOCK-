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
struct amdgpu_device {struct {struct amdgpu_ring gfx_ring[1],compute_ring[1];} gfx;};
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
#include "stats.inc"
static void show(void){
 char b[PAGE_SIZE];
 int n=native317_ops.get(b,NULL);
 assert(n>0&&n<(int)sizeof(b)&&strlen(b)==(size_t)n);
 fputs(b,stdout);assert(native341_ops.get(b,NULL)>0);fputs(b,stderr);
}
static void *burst(void *p){
 for(int i=0;i<10000;i++)native317_precommit(p,1,7,true,(u32)(7-1u));
 return NULL;
}
int main(void){
 struct amdgpu_device dev={0};
 struct amdgpu_ring *g=dev.gfx.gfx_ring,*c=dev.gfx.compute_ring,other={.adev=&dev};
 g->adev=c->adev=&dev;
 u32 wb=0xfffffffdU,cwb=0;
 char b[PAGE_SIZE];
 assert(native317_ops.get(b,NULL)==-EACCES);
 assert(native341_ops.get(b,NULL)==-EACCES);
 allowed=1;
 show();
 g->fence_drv.cpu_addr=&wb;
 native317_precommit(g,1,0xfffffffeU,true,(u32)(0xfffffffeU-1u));
 native317_progress(g);
 show();
 wb=g->fence_drv.last_seq=0xfffffffeU;
 native317_progress(g);
 show();
 native317_precommit(g,1,0,true,(u32)(0-1u));
 show();
 wb=g->fence_drv.last_seq=0;
 native317_progress(g);
 show();
 native317_precommit(c,1,8,true,(u32)(8-1u));
 native317_progress(c);
 show();
 c->fence_drv.cpu_addr=&cwb;
 cwb=c->fence_drv.last_seq=8;
 native317_progress(c);
 show();
 native317_precommit(c,3,10,true,(u32)(10-1u));
 cwb=c->fence_drv.last_seq=10;
 native317_progress(c);
 show();
 native317_precommit(&other,1,2,true,(u32)(2-1u));
 native317_progress(&other);
 show();
 native198_fault=1;
 show();
 pthread_t workers[4];
 for(int i=0;i<4;i++)assert(!pthread_create(&workers[i],NULL,burst,g));
 for(int i=0;i<4;i++)assert(!pthread_join(workers[i],NULL));
 assert(native317_stats.gfx.pre==40002&&native317_stats.compute.pre==2);
 show();

 native341_holds=2;
 native317_precommit(g,1,1,true,0);
 wb=g->fence_drv.last_seq=0;
 native317_progress(g);
 assert(native341_ops.get(b,NULL)>0);fputs(b,stderr);
 native317_precommit(g,1,2,false,99);
 assert(native341_ops.get(b,NULL)>0);fputs(b,stderr);
}
