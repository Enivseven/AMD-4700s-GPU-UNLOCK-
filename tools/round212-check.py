"""Compile the driver's wait wrapper against simulated timelines, without GPU access."""
from pathlib import Path
import tempfile,subprocess,sys
s=(Path(sys.argv[1])/'amdgpu_drv.c').read_text()
code=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
typedef int32_t s32;
typedef uint64_t u64;
#define NSEC_PER_SEC 1000000000ULL
#define ktime_get_ns() (3*NSEC_PER_SEC)
#define AMDGPU_HW_IP_GFX 0
#define AMDGPU_HW_IP_COMPUTE 1
#define le32_to_cpu(x) (x)
#define READ_ONCE(x) (x)
#define atomic_read(x) (*(x))
#define atomic_xchg(x,v) __atomic_exchange_n(x,v,__ATOMIC_SEQ_CST)
#define dev_err(...) ((void)0)
#define dev_warn_ratelimited(...) ((void)0)
struct amdgpu_fence_driver {bool initialized; u32 *cpu_addr,sync_seq; int last_seq;};
struct amdgpu_ring {struct amdgpu_fence_driver fence_drv;};
struct pci_dev {int device;};
struct amdgpu_device {bool accel_working; struct pci_dev *pdev;
 struct {struct amdgpu_ring gfx_ring[1],compute_ring[1];} gfx;};
struct drm_file {int dummy;};
struct drm_device {struct amdgpu_device *d;};
union drm_amdgpu_wait_cs {struct {u64 timeout;u32 ip_type,ip_instance,ring;} in; struct {u64 status;} out;};
#define drm_to_adev(x) ((x)->d)
static int native198_fault,progress,mode,active=1,bound=1,auth=1;
#define native198_faulted(x) (native198_fault)
#define native199_binding(x) (bound)
#define compute122_active(x) (active)
#define native180_authorized() (auth)
static void native205_progress(struct amdgpu_ring *r){assert(r);progress++;}
static int amdgpu_cs_wait_ioctl(struct drm_device *dev,void *data,struct drm_file *file){
 union drm_amdgpu_wait_cs *w=data;
 struct amdgpu_fence_driver *d=&dev->d->gfx.gfx_ring[0].fence_drv;
 if(mode==1)return -EINTR;
 if(mode==2)return -ETIMEDOUT;
 if(mode==3)(*d->cpu_addr)++;
 if(mode==4)d->last_seq++;
 if(mode==5)d->sync_seq++;
 if(mode==6)d->initialized=false;
 w->out.status=mode!=7;
 return 0;
}
'''
code+=s[s.index('static bool native199_cap('):s.index('static int native199_idle(')]
code+=s[s.index('struct native212_sample {'):s.index('static int native176_open(',s.index('struct native212_sample {'))]
code+=r'''
int main(void){
 for(int i=0;i<22;i++){
    u32 wb=12;
    struct pci_dev pci={0x13fd};
    struct amdgpu_device a={true,&pci};
    struct drm_device dev={&a};
    struct amdgpu_fence_driver *f=&a.gfx.gfx_ring[0].fence_drv;
    *f=(struct amdgpu_fence_driver){true,&wb,13,12};
    union drm_amdgpu_wait_cs w={.in={UINT64_MAX,0,0,0}};
    int want=-ETIMEDOUT;
    native198_fault=progress=0;mode=i;bound=active=auth=1;
    switch(i){
      case 1:want=-EINTR;break;
      case 7:want=0;break;
      case 8:w.in.timeout=0;want=0;break;
      case 9:w.in.timeout=4*NSEC_PER_SEC;want=0;break;
      case 10:w.in.ring=1;break;
      case 11:w.in.ip_instance=1;break;
      case 12:w.in.ip_type=2;break;
      case 13:pci.device=0x13fe;break;
      case 14:f->sync_seq=12;break;
      case 15:f->cpu_addr=NULL;break;
      case 16:bound=0;break;
      case 17:auth=0;want=-EPERM;break;
      case 18:active=0;want=-ENODEV;break;
      case 19:wb=UINT32_MAX;f->last_seq=-1;f->sync_seq=0;break;
      case 20:w.in.ip_type=1;a.gfx.compute_ring[0].fence_drv=*f;break;
      case 21:f->last_seq=11;break;
    }
    assert(native180_wait_cs(&dev,&w,NULL)==want);
    assert(native198_fault==(i==0||i==5||i==19||i==20));
    assert(progress==native198_fault);
    if(native198_fault)assert(native180_wait_cs(&dev,&w,NULL)==-EIO);
 }
 puts("PASS 22 simulated waits including progress, wrap, deadlines, errors and device isolation");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'check'
    subprocess.run(['cc','-x','c','-Wall','-Werror','-fanalyzer','-','-o',p],input=code,text=True,check=True)
    subprocess.run([p],check=True)
