from pathlib import Path
import tempfile,subprocess,sys
src=Path(sys.argv[1])
s=(src/'amdgpu_fence.c').read_text()
i=s.index('bool amdgpu_fence_process(struct amdgpu_ring *ring)\n{')
body=s[i:s.index('\n}',i)+2]
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
#include "native356.h"
struct dma_fence {int fired;};
struct amdgpu_fence {struct dma_fence base; int wptr;};
struct amdgpu_fence_driver {u32 last_seq,sync_seq,num_fences_mask,signalled_wptr;
 struct dma_fence *fences[4];};
struct amdgpu_ring {struct amdgpu_device *adev; struct amdgpu_fence_driver fence_drv;};
struct pci {int device;};
struct amdgpu_device {struct pci *pdev;struct {struct amdgpu_ring gfx_ring[1],compute_ring[1];} gfx;};
static int drops,signals,progress,warnings,n,collide;
static u32 samples[4];
#define native199_binding(a) true
#define unlikely(a) (a)
#define atomic_read(p) (*(p))
#define READ_ONCE(v) (v)
#define amdgpu_fence_read(r) (samples[n++])
static u32 atomic_cmpxchg(u32 *p,u32 old,u32 val){
 if(collide){collide=0; ++*p;}
 u32 prev=*p;if(prev==old)*p=val;return prev;}
#define timer_delete(p) false
#define amdgpu_fence_schedule_fallback(r) ((void)0)
#define native317_progress(r) (++progress)
#define rcu_dereference_protected(p,b) (p)
#define RCU_INIT_POINTER(p,v) ((p)=(v))
#define container_of(p,t,m) ((t *)(p))
#define dma_fence_signal(f) do {assert(!(f)->fired++);signals++;}while(0)
#define dma_fence_put(f) assert((f)->fired==1)
#define pm_runtime_put_autosuspend(p) (++drops)
#define dev_warn_ratelimited(...) (++warnings)
''' +body+r'''
int main(void){
 struct pci p={0x13fd};
 struct amdgpu_device a={.pdev=&p};
 unsigned cases=0;
 for(unsigned k=0;k<2;k++)
 for(unsigned i=0;i<32;i++)
 for(unsigned span=0;span<=4;span++)
 for(int delta=-5;delta<=8;delta++){
  struct amdgpu_ring *r=k?a.gfx.compute_ring:a.gfx.gfx_ring;
  struct amdgpu_fence f[4]={0};
  u32 last=i-16U;
  r->adev=&a;
  struct amdgpu_fence_driver *d=&r->fence_drv;
  d->last_seq=last; d->sync_seq=last+span;d->num_fences_mask=3;
  for(int j=0;j<4;j++)d->fences[j]=&f[j].base;
  samples[0]=samples[1]=last+delta;
  drops=signals=progress=warnings=n=0;
  bool valid=delta>=0 && delta<=(int)span;
  int advance=valid?delta:0;
  assert(amdgpu_fence_process(r)==(advance>0));
  assert(d->last_seq==last+advance && drops==advance && signals==advance);
  assert(warnings==!valid && progress==(advance>0));
  for(int j=1;j<=4;j++) assert((d->fences[(last+j)&3]==NULL)==(j<=advance));
  cases++;
 }
 struct amdgpu_ring *r=a.gfx.gfx_ring;
 struct amdgpu_fence_driver *d=&r->fence_drv;
 *d=(struct amdgpu_fence_driver){.last_seq=47,.sync_seq=48,.num_fences_mask=3};
 samples[0]=99;samples[1]=48;n=warnings=0;
 assert(amdgpu_fence_process(r)&&d->last_seq==48&&!warnings&&n==2);
 d->sync_seq=50;samples[0]=48;samples[1]=50;n=0;collide=1;
 assert(amdgpu_fence_process(r)&&d->last_seq==50&&n==2);
 assert(!native356_in_window(1,2,0x80000001U));
 puts("PASS transient resample, concurrent advance, ambiguous span");
 printf("PASS %u simulated ring cases\n",cases);
}
'''
with tempfile.TemporaryDirectory() as t:
    exe=Path(t)/'check'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-I',str(src),'-x','c','-','-o',str(exe)],input=c,text=True,check=True)
    subprocess.run([exe],check=True)
