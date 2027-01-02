"""Compile the actual containment helpers against fake files and fences. No GPU I/O."""
import pathlib, subprocess, tempfile,sys
root=pathlib.Path(sys.argv[1])
drv=(root/'amdgpu_drv.c').read_text()
def extract(start,end):
    a=drv.index(start)
    return drv[a:drv.index(end,a)]
source=r'''
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
typedef uint64_t u64;
typedef uint32_t u32;
struct amdgpu_device { bool fault; };
struct file { int refs; };
struct dma_fence_cb { int unused; };
struct dma_fence {
    bool signaled; u64 seqno;
    int refs;
    struct dma_fence_cb *cb;
    void (*fn)(struct dma_fence *,struct dma_fence_cb *);
};
struct amdgpu_fence_driver {bool initialized; struct dma_fence **fences; u32 sync_seq,num_fences_mask;};
struct amdgpu_ring {struct amdgpu_fence_driver fence_drv; struct amdgpu_device *adev; const char *name;};
struct list_head {struct list_head *next,*prev;};
#define LIST_HEAD(x) struct list_head x={&x,&x}
#define DEFINE_SPINLOCK(x) int x
#define spin_lock_irqsave(l,f) do {assert(!*(l)); *(l)=1; f=0;} while(0)
#define spin_unlock_irqrestore(l,f) do {assert(*(l) && !f); *(l)=0;} while(0)
#define container_of(p,t,n) ((t *)((char *)(p)-offsetof(t,n)))
#define list_for_each_entry(i,l,m) for(struct list_head *n=(l)->next;n!=(l)&&((i)=container_of(n,__typeof__(*i),m));n=n->next)
static void list_add(struct list_head *n,struct list_head *l){
 n->next=l->next;n->prev=l;l->next->prev=n;l->next=n;
}
static void list_del(struct list_head *n){n->prev->next=n->next;n->next->prev=n->prev;}
static int mode;
static struct file *get_file(struct file *f){++f->refs;return f;}
static void fput(struct file *f){assert(f->refs>0);--f->refs;}
#define kfree free
#define kmalloc(n,flags) (mode==3 ? NULL : malloc(n))
#define dev_err_ratelimited(...) ((void)0)
#define dev_warn_ratelimited(...) ((void)0)
#define rcu_read_lock() ((void)0)
#define rcu_read_unlock() ((void)0)
#define READ_ONCE(x) (x)
static struct dma_fence *dma_fence_get_rcu_safe(struct dma_fence **p){
 if(*p)++(*p)->refs;
 return *p;
}
static void dma_fence_put(struct dma_fence *f){assert(f->refs>1);--f->refs;}
static int dma_fence_add_callback(struct dma_fence *f,struct dma_fence_cb *cb,
                                 void (*fn)(struct dma_fence *,struct dma_fence_cb *)){
 if(mode==1)return -ENOENT;
 if(mode==2){fn(f,cb);return 0;}
 assert(!f->cb);f->cb=cb;f->fn=fn;return 0;
}
#define min_t(t,a,b) ((t)(a)<(t)(b)?(t)(a):(t)(b))
#define msecs_to_jiffies(ms) (ms)
#define DMA_RESV_USAGE_READ 2
struct dma_resv {struct dma_fence *slots[3]; long wait;};
struct dma_resv_iter {struct dma_resv *r; int n;};
static int begun,ended,waited;
static long dma_resv_wait_timeout(struct dma_resv *r,int usage,bool intr,long timeout){
 assert(!intr && usage==2 && timeout>0 && timeout<=2000); waited=timeout;return r->wait;
}
static void dma_resv_iter_begin(struct dma_resv_iter *it,struct dma_resv *r,int usage){
 assert(usage==2);begun++;it->r=r;
}
static void dma_resv_iter_end(struct dma_resv_iter *it){ended++;}
#define dma_resv_for_each_fence_unlocked(it,f) for((it)->n=0;(it)->n<3 && ((f)=(it)->r->slots[(it)->n]);(it)->n++)
static bool dma_fence_is_signaled(struct dma_fence *f){return f->signaled;}
#define NSEC_PER_SEC 1000000000ULL
#define ktime_get_ns() (3*NSEC_PER_SEC)
static bool native198_faulted(struct amdgpu_device *d){return d->fault;}
'''
source+=extract('static DEFINE_SPINLOCK(native199_lock);','static atomic_t native198_fault =')
source+=extract('static bool native199_cap(', 'static int native199_idle(')
source+=r'''
int main(void){
 struct amdgpu_device d={0};
 u64 values[]={0,1,3*NSEC_PER_SEC,4*NSEC_PER_SEC,8*NSEC_PER_SEC,8*NSEC_PER_SEC+1,UINT64_MAX};
 for(unsigned i=0;i<7;i++){
    u64 t=values[i];
    assert(native199_cap(&t)==(i>=5));
    assert(t==(i>=5?8*NSEC_PER_SEC:values[i]));
 }
 for(int fault=0;fault<2;fault++)for(int cap=0;cap<2;cap++)for(int busy=0;busy<2;busy++){
    d.fault=fault;
    assert(native199_result(&d,-EINTR,cap,busy)==-EINTR);
    assert(native199_result(&d,0,cap,busy)==(fault?-EIO:cap&&busy?-ETIMEDOUT:0));
 }
 struct dma_fence a={.refs=1},b={.refs=1},*slots[2]={NULL,&a};
 struct amdgpu_ring r={{true,slots,1,1}};
 struct file file={1};
 for(mode=1;mode<=3;mode++){
    native199_defer(&file,&r);
    assert(!native341_holds && file.refs==1 && a.refs==1 && !a.cb);
 }
 mode=0;
 r.fence_drv.sync_seq=0;
 native199_defer(&file,&r);
 assert(file.refs==1);
 r.fence_drv.sync_seq=1;
 for(int i=0;i<200;i++)native199_defer(&file,&r);
 assert(native341_holds==1 && file.refs==2 && a.refs==1 && a.cb);
 slots[0]=&b;r.fence_drv.sync_seq=2;
 native199_defer(&file,&r);
 assert(native341_holds==2 && file.refs==3 && b.refs==1 && b.cb);
 fput(&file);
 b.fn(&b,b.cb);assert(file.refs==1);
 a.fn(&a,a.cb);assert(file.refs==0);
 assert(!native341_holds && native199_holds.next==&native199_holds && !native199_lock);
 struct dma_fence c={.refs=1}, z={.refs=1,.signaled=true};
 struct dma_resv resv={{&z,&c,&c},1};
 struct file closing={1};
 assert(native203_drain(&closing,&d,&resv,9000)==1 && waited==2000 && !begun);
 resv.wait=0;
 assert(!native203_drain(&closing,&d,&resv,130) && waited==130);
 assert(native341_holds==1 && closing.refs==2 && !z.cb && c.cb && begun==1 && ended==1);
 assert(native203_drain(&closing,&d,&resv,-EINTR)==-EINTR);
 assert(native341_holds==1 && closing.refs==2 && waited==130 && begun==2 && ended==2);
 fput(&closing);c.fn(&c,c.cb);assert(!closing.refs);
 assert(!native341_holds && native199_holds.next==&native199_holds && !native199_lock);
 puts("PASS bounded exit, no wait on interrupted budget, duplicate VM fences, signaled fence, balanced iterator");
 puts("PASS deadlines, error precedence, empty slot, allocation failure, callback race, duplicate closes and two pending fences");
}
'''
with tempfile.TemporaryDirectory() as td:
    path=pathlib.Path(td)
    (path/'test.c').write_text(source)
    subprocess.run(['cc','-std=gnu11','-O1','-g','-Wall','-Werror','-fanalyzer','test.c','-o','test'],cwd=path,check=True)
    subprocess.run(['./test'],cwd=path,check=True)
