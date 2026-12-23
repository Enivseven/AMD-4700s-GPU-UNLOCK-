#include <stdint.h>
#include <errno.h>
#include <assert.h>
#include <stddef.h>
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_irq_src {int x;};
struct amdgpu_device {struct {struct amdgpu_irq_src eop_irq;} gfx;struct {int installed;struct {int enabled;} ih;} irq;struct {u32 wb[1];}wb;};
struct amdgpu_ring {struct amdgpu_device *adev;struct {int initialized;struct amdgpu_irq_src *irq_src;int irq_type;u32 sync_seq,last_seq;} fence_drv;int me,pipe,queue;struct {int ready;}sched;struct ops {int test_ib;}*funcs;};
static int mode,refs,submitted;
#define DEFINE_MUTEX(n) int n
#define DECLARE_COMPLETION(n) int n
#define mutex_lock(n) assert(!(*(n))++)
#define mutex_unlock(n) assert((*(n))--==1)
#define AMDGPU_CP_IRQ_COMPUTE_MEC1_PIPE0_EOP 3
#define U32_MAX UINT32_MAX
#define CP_ME1_PIPE0_INT_CNTL__TIME_STAMP_INT_ENABLE_MASK 1
#define dev_info(...) ((void)0)
#define RREG32_SOC15(...) (mode==1?U32_MAX:refs&&mode!=3?1u:0u)
#define amdgpu_irq_get(a,s,t) (mode==2?-EINVAL:(++refs,0))
#define amdgpu_irq_put(a,s,t) (--refs,mode==8?-EIO:0)
#define amdgpu_ring_alloc(q,n) (mode==4?-ENOMEM:0)
#define WRITE_ONCE(x,y) (x)=(y)
#define READ_ONCE(x) (x)
#define le32_to_cpu(x) (x)
#define cpu_to_le32(x) (x)
#define dma_wmb() ((void)0)
#define dma_rmb() ((void)0)
#define reinit_completion(p) (*(p)=0)
#define amdgpu_ring_emit_fence(q,a,c,f) do{assert(gfx114_owner==q&&refs==1);submitted++;if(mode!=6)adev->wb.wb[0]=c;}while(0)
#define amdgpu_ring_commit(q) (gfx114_done=mode!=5)
#define wait_for_completion_timeout(p,t) (*(p))
#define gfx10_kcq93_state(q,p,m) (mode==7?-EIO:0)
#define atomic_read(p) (*(p))
#define amdgpu_ring_test_helper(q) (mode==10?-EIO:((q)->sched.ready=1,0))
static int test_ib(struct amdgpu_ring *q){
 assert(refs==1&&q->sched.ready);q->fence_drv.sync_seq++;
 if(mode==11)return -ETIMEDOUT;
 if(mode!=12)q->fence_drv.last_seq++;
 return 0;
}
#define amdgpu_ring_test_ib(q,t) test_ib(q)
struct gfx10_shader94 {int dummy;};
#define gfx10_shader94_run(q,s,slot,addr) (assert((q)->sched.ready && refs==1),0)
#include "round116-irq.c"
int main(void){
 int rc[]={0,-EIO,-EINVAL,-EIO,-ENOMEM,-ETIMEDOUT,-EIO,-EIO,-EIO,-ENODEV,-EIO,-ETIMEDOUT,-EIO,-EINVAL};
 struct amdgpu_device a={.irq={1,{1}}};
 struct amdgpu_ring q={&a,{1,&a.gfx.eop_irq,3},1,0,0};
 struct ops ops={1};q.funcs=&ops;
 for(mode=0;mode<14;mode++){
 q.fence_drv.sync_seq=q.fence_drv.last_seq=0;ops.test_ib=mode!=13;
 submitted=0;a.irq.ih.enabled=mode!=9;
 assert(gfx10_irq114(&q,0,0x1000,NULL)==rc[mode]);
 assert(!refs&&!gfx114_owner&&!gfx114_mutex&&!q.sched.ready&&submitted==(mode==0||(mode>=5&&mode!=9)));
 }
}
