from pathlib import Path
import tempfile,subprocess
b=Path(__file__).resolve().parent
src=(Path((b/'round116-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static u32 gfx10_array110('):src.index('struct gfx10_shader94 {')]+src[src.index('struct gfx10_deferred96 {'):src.index('static int gfx10_kiq89_trial(')]
c=r'''
#include <stdint.h>
#define BIT(x) (1U<<(x))
#define prime_shader_se 3
static unsigned prime_shader_sa=1;
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <stdlib.h>
struct list_head {int v;};
struct gfx10_shader94 {void *bo;};
#define LIST_HEAD(n) struct gfx10_deferred96 *pending
#define DEFINE_MUTEX(n) int lock96
#define mutex_lock(n) assert(!lock96++)
#define mutex_unlock(n) assert(lock96--==1)
#define list_add_tail(n,h) pending=d
#define list_del(n) pending=NULL
#define list_for_each_entry_safe(d,next,h,n) for(d=pending,next=NULL;d;d=next)
#define kzalloc(sz,gfp) calloc(1,sz)
#define kfree free
#define prime_shader_trial 1
#define gfx10_irq114(q,slot,addr,s) ((s)->bo=(q),0)
#define gfx10_shader94_run(q,s,slot,addr) ((s)->bo=(q),0)
static int released;
#define amdgpu_bo_free_kernel(b,g,c) do {if(*(b))released++;}while(0)
typedef uint32_t u32;
typedef uint64_t u64;
struct funcs {int type,test_ring,emit_fence;};
struct v10_compute_mqd {u32 compute_static_thread_mgmt_se0,compute_static_thread_mgmt_se1;};
struct amdgpu_ring {void *mqd_ptr;struct funcs *funcs; int ring,mqd_obj,wptr_cpu_addr,rptr_cpu_addr,use_doorbell,wptr,me,pipe,queue; struct {int ready;} sched;};
struct pmf {int kiq_set_resources,kiq_map_queues,kiq_unmap_queues;};
struct amdgpu_kiq {struct pmf *pmf;struct amdgpu_ring ring;};
struct amdgpu_device {struct {struct amdgpu_kiq kiq[1]; struct amdgpu_ring compute_ring[1];int num_compute_rings;}gfx;struct {u32 *wb;u64 gpu_addr;}wb;struct {u64 gart_start,gart_end;}gmc;unsigned usec_timeout;};
static int mode,fences,freed,maps,tests;
static u32 wb;
#define prime_kiq_both 1
#define AMDGPU_RING_TYPE_COMPUTE 1
#define amdgpu_gfx_is_mec_queue_enabled(...) 1
#define amdgpu_device_wb_get(a,s) (*(s)=0,0)
#define IS_ALIGNED(x,y) (!((x)%y))
#define WRITE_ONCE(x,v) ((x)=(v))
#define READ_ONCE(x) (mode==12?0:(x))
#define le32_to_cpu(x) (x)
#define cpu_to_le32(x) (x)
#define gfx_v10_0_kcq_init_queue(q,x) 0
#define dma_wmb() ((void)0)
#define amdgpu_device_flush_hdp(a,b) ((void)0)
#define dev_info(...) ((void)0)
#define amdgpu_ring_test_ring(q) (++tests,mode==4?-ETIMEDOUT:0)
#define RREG32_SOC15(g,b,r) (mode==5?0xcafedead:0xdeadbeef)
#define amdgpu_ring_alloc(q,n) (mode==6?-ENOMEM:0)
#define amdgpu_ring_emit_fence(q,a,c,f) do{fences++;if(mode!=7)wb=c;}while(0)
#define amdgpu_ring_commit(q) ((void)0)
#define udelay(x) ((void)0)
#define amdgpu_device_wb_free(a,s) freed++
static int gfx10_kcq93_map(struct amdgpu_ring *q,bool map,bool *issued){
 struct v10_compute_mqd *m=q->mqd_ptr; assert(m->compute_static_thread_mgmt_se0==1 && m->compute_static_thread_mgmt_se1==1); maps++;*issued=mode!=1;
 return mode==1?-ENOMEM:(map?mode==2:mode==8)?-ETIMEDOUT:0;
}
static int gfx10_kcq93_state(struct amdgpu_ring *q,const char *phase,bool mapped){
 return (mode==3&&mapped)||(mode==9&&maps==2)?-EIO:0;
}
''' +fn+r'''
int main(void){
 int rc[]={0,-ENOMEM,-ETIMEDOUT,-EIO,-ETIMEDOUT,-EIO,-ENOMEM,-ETIMEDOUT,-EIO,-EIO,-EINVAL,-ERANGE,-EIO};
 for(mode=0;mode<13;mode++){
 struct amdgpu_device a={.usec_timeout=5};
 struct funcs f={1,1,1};struct pmf pm={1,1,1};
 a.gfx.kiq[0].pmf=&pm;a.gfx.kiq[0].ring.me=2;a.gfx.num_compute_rings=1;
 a.wb.wb=&wb;a.wb.gpu_addr=mode==11?9999:128;a.gmc.gart_end=4095;
 struct amdgpu_ring *q=a.gfx.compute_ring;
 q->funcs=&f;q->ring=q->mqd_obj=q->wptr_cpu_addr=q->rptr_cpu_addr=q->use_doorbell=q->me=1;
 struct v10_compute_mqd m={};q->mqd_ptr=&m; q->pipe=mode==10;
 bool clean=true;
 maps=tests=freed=fences=released=0;
 assert(gfx10_kcq93_trial(&a,&clean)==rc[mode]);
 assert(clean==(mode!=2 && mode!=8 && mode!=9));
 assert(freed==(clean&&mode!=10));
 assert(!!pending==!clean);
 struct amdgpu_device other={};
 gfx10_shader96_fini(&other);
 assert(!!pending==!clean);
 assert(released==(mode==0));
 gfx10_shader96_fini(&a);
 gfx10_shader96_fini(&a);
 assert(!pending && !lock96 && freed==(mode!=10));
 assert(released==(mode==0||mode==8||mode==9));
 assert(fences==(mode==0||mode==7||mode==8||mode==9));
 assert(maps==(mode>=10?0:mode==1||mode==2?1:2));
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS 13 KCQ control-flow cases: success, allocation and mapping failures, scratch, fence, cleanup, wrong queue, address, mask readback mismatch')
