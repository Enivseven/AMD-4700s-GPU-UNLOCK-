"""Compile the candidate's actual selection, emission wrappers and retirement code with mock hardware."""
from pathlib import Path
import tempfile,subprocess
root=Path(Path('build-dir.txt').read_text().strip())/'amd/amdgpu'
def function(file,signature):
 s=(root/file).read_text()
 i=s.index(signature)
 return s[i:s.index('\n}',i)+2]+'\n'
f='amdgpu_fence.c'
source=r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
typedef uint32_t u32;
struct dma_fence {u32 seq;};
struct amdgpu_fence {struct dma_fence base; u32 wptr;};
struct amdgpu_fence_driver {u32 last_seq,sync_seq,num_fences_mask,signalled_wptr;struct dma_fence *fences[8];};
struct amdgpu_ring {struct amdgpu_device *adev; struct amdgpu_fence_driver fence_drv; int vm_hub;};
struct pci {int device;};
struct amdgpu_device {struct pci *pdev;struct {struct amdgpu_ring gfx_ring[2];} gfx;};
struct amdgpu_job {int vm,vmid,num_ibs,preamble_status,gang_submit;struct {int flags;} ibs[2];};
static bool prime_batch489,bound=true,active=true;
#define native199_binding(a) bound
#define compute122_active(a) active
#define AMDGPU_GFXHUB(x) (x)
#define AMDGPU_PREAMBLE_IB_PRESENT 1
#define AMDGPU_IB_FLAG_PREAMBLE 2
#define AMDGPU_FENCE_FLAG_INT 4
#define atomic_read(x) (*(x))
#define atomic_cmpxchg(p,a,b) ((*(p)==(a))?(*(p)=(b),(a)):*(p))
#define timer_delete(x) 0
#define amdgpu_fence_schedule_fallback(r) assert(0)
#define unlikely(x) (x)
#define native317_progress(r) ((void)0)
#define rcu_dereference_protected(x,y) (x)
#define RCU_INIT_POINTER(x,y) ((x)=(y))
#define container_of(x,t,m) ((t*)(x))
#define dma_fence_put(x) ((void)0)
static u32 wb,expected;
static int signals,puts_pm,irq_count;
#define amdgpu_fence_read(r) wb
#define native471_event(r,e) ((void)0)
#define pm_runtime_put_autosuspend(d) (++puts_pm)
static int dma_fence_signal(struct dma_fence *d){assert(d->seq==++expected);signals++;return 0;}
static int emit489(struct amdgpu_ring *r,struct amdgpu_fence *af,unsigned int flags){
 struct amdgpu_fence_driver *d=&r->fence_drv;
 af->base.seq=af->wptr=++d->sync_seq;
 assert(!d->fences[d->sync_seq&7]);
 d->fences[d->sync_seq&7]=&af->base;
 irq_count+=!!(flags&AMDGPU_FENCE_FLAG_INT);
 return 0;
}
'''
source+=function('amdgpu_vm.c','static bool batch489(')
for name in ['int amdgpu_fence_emit(','int native489_emit_vm(','bool amdgpu_fence_process(']:source+=function(f,name)
source+=r'''
int main(void){
 struct pci p={0x13fd};struct amdgpu_device a={.pdev=&p};
 struct amdgpu_ring *r=a.gfx.gfx_ring;r->adev=(r+1)->adev=&a;
 struct amdgpu_job j={.vm=1,.vmid=1,.num_ibs=2,.preamble_status=1,.ibs={{2},{0}}};
 #define ok() batch489(r,&j,1,1,0,0)
 assert(!ok());prime_batch489=1;assert(ok());
 #define reject(field,v) do{int old=field;field=v;assert(!ok());field=old;}while(0)
 reject(p.device,0);reject(bound,0);reject(active,0);reject(r->vm_hub,1);
 reject(j.vm,0);reject(j.vmid,2);reject(j.num_ibs,1);reject(j.preamble_status,0);
 reject(j.ibs[0].flags,0);reject(j.ibs[1].flags,1);reject(j.gang_submit,1);
 reject(r->fence_drv.sync_seq,1);
 assert(!batch489(r+1,&j,1,1,0,0));
 for(int i=0;i<16;i++)assert(batch489(r,&j,i&1,i&2,i&4,i&8)==(i==3));
 struct amdgpu_fence_driver *d=&r->fence_drv;d->num_fences_mask=7;
 expected=wb=d->sync_seq=d->last_seq=UINT32_MAX-100;
 for(int i=0;i<100000;i++){
  struct amdgpu_fence vm={0},job={0};
  assert(ok());native489_emit_vm(r,&vm);assert(!ok()&&irq_count==i);
  amdgpu_fence_emit(r,&job,0);assert(irq_count==i+1);
  assert(!amdgpu_fence_process(r));
  if(i%2){wb=vm.base.seq;assert(amdgpu_fence_process(r));assert(signals==2*i+1);}
  wb=job.base.seq;assert(amdgpu_fence_process(r));assert(!amdgpu_fence_process(r));
  assert(d->signalled_wptr==wb&&signals==2*i+2&&puts_pm==signals&&ok());
 }
 printf("PASS %d mock job IRQs, %d ordered signals, %d PM puts, wrap and split writeback\n",irq_count,signals,puts_pm);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/check'
 subprocess.run(['cc','-x','c','-std=c11','-Wall','-Werror','-fsanitize=undefined','-fsanitize-undefined-trap-on-error','-o',exe,'-'],input=source,text=True,check=True)
 subprocess.run([exe],check=True)
