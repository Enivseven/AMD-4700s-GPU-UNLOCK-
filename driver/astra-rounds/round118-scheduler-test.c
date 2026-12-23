#include <stddef.h>
#include <assert.h>
#include <errno.h>
#include <stdint.h>
typedef unsigned u32;
typedef uint64_t u64;
struct drm_gpu_scheduler {int ready, credit_count; void *ops;};
struct drm_sched_entity {int unused;};
struct drm_sched_init_args {void *ops; int num_rqs, credit_limit, timeout; char *name; void *dev;};
struct gfx10_shader94 {int unused;};
struct dev {void *dev;};
struct amdgpu_ring {struct drm_gpu_scheduler sched; int no_scheduler,num_hw_submission; char *name; struct dev *adev; struct {int initialized,last_seq,sync_seq;} fence_drv;};
static int mode,init,entities,drain,cancel,amdgpu_sched_ops;
#define DRM_SCHED_PRIORITY_COUNT 4
#define DRM_SCHED_PRIORITY_KERNEL 0
#define MAX_SCHEDULE_TIMEOUT 999
#define atomic_read(x) (*(x))
#define dev_info(...) ((void)0)
#define drm_sched_init(s,a) (assert((a)->credit_limit==1 && (a)->ops==&amdgpu_sched_ops), (s)->ops=(a)->ops, mode==1?-ENOMEM:(init++,0))
#define drm_sched_entity_init(e,p,s,n,g) ((void)(e),assert(init==1 && n==1),mode==2?-EINVAL:(entities++,0))
#define gfx10_shader94_run(q,b,l,a,e) (assert(entities==1), mode==3?((q)->fence_drv.sync_seq++,-ETIMEDOUT):mode==4?-EIO:0)
#define flush_workqueue(w) (++drain)
#define amdgpu_fence_driver_force_completion(q) (assert(drain==1 && entities==1),cancel++)
#define drm_sched_entity_destroy(e) assert(entities--==1)
#define drm_sched_fini(s) assert(init--==1 && !entities)
#include "round118-scheduler.c"
int main(void){
 int rc[]={0,-ENOMEM,-EINVAL,-ETIMEDOUT,-EIO,-EIO,-EINVAL,-EINVAL};
 for(mode=0;mode<8;mode++){
 struct dev d={};struct amdgpu_ring q={.adev=&d,.sched.ready=mode!=6,.sched.credit_count=mode==5,.num_hw_submission=1,.fence_drv.initialized=mode!=7};
 cancel=drain=0;
 assert(gfx10_sched118(&q,0,0,0)==rc[mode]);
 assert(!entities&&!init&&!q.sched.ops&&cancel==(mode==3));
 assert(drain==((mode==0||(mode>=3&&mode<=5))?2:0));
 }
}
