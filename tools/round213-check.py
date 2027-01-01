"""Offline branch checks for the experimental native scheduler timeout guard."""
from pathlib import Path
import tempfile,subprocess,sys
d=Path(sys.argv[1])
drv=(d/'amdgpu_drv.c').read_text()
job=(d/'amdgpu_job.c').read_text()
hook=drv[drv.index('void native213_unrecovered('):drv.index('static void native205_check_exit(')]
a=job.index('if (amdgpu_device_should_recover_gpu(ring->adev))',job.index('amdgpu_job_timedout('))
branch=job[a:job.index('\nexit:',a)]
assert job.count('native213_unrecovered(adev, ring);')==2
assert 'native198_faulted(adev)' in job[job.index('amdgpu_job_run('):]
code=r'''
#include <stdbool.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
struct pci {int device;};
struct amdgpu_ring {struct amdgpu_device *adev; int sched;};
struct amdgpu_device {struct pci *pdev;struct {struct amdgpu_ring gfx_ring[1],compute_ring[1];} gfx;
 struct {bool tdr_debug;} virt;};
struct amdgpu_reset_context {int method,src,flags; struct amdgpu_device *reset_req_dev;};
#define AMD_RESET_METHOD_NONE 0
#define AMDGPU_RESET_SRC_JOB 0
#define clear_bit(a,b) ((void)0)
#define set_bit(a,b) ((void)0)
#define amdgpu_sriov_vf(a) false
#define dev_err(...) ((void)0)
#define amdgpu_device_should_recover_gpu(a) recover
#define amdgpu_device_gpu_recover(a,b,c) (calls++,result)
#define drm_sched_suspend_timeout(a) (++suspends)
#define native199_binding(a) bound
#define compute122_active(a) active
#define atomic_xchg(a,b) __atomic_exchange_n(a,b,__ATOMIC_SEQ_CST)
static int recover,bound,active,calls,result,suspends,native198_fault;
''' + hook + '''
static void timeout(struct amdgpu_device *adev, struct amdgpu_ring *ring){
 int r;
''' +branch+'''
}
int main(void){
 int count=0;
 for(int i=0;i<64;i++) for(int queue=0;queue<3;queue++){
   struct pci p={i&1?0x13fd:0x13fe};
   struct amdgpu_device d={.pdev=&p};
   struct amdgpu_ring other={0};
   struct amdgpu_ring *ring=queue==0?d.gfx.gfx_ring:queue==1?d.gfx.compute_ring:&other;
   ring->adev=&d;
   bound=!!(i&2);active=!!(i&4);recover=!!(i&8);result=i&16?-1:0;
   native198_fault=!!(i&32);calls=suspends=0;
   bool expected=native198_fault || ((i&7)==7 && queue<2 && (!recover||result));
   timeout(&d,ring);
   assert(calls==recover && suspends==!recover);
   assert(native198_fault==expected);
   count++;
 }
 printf("PASS %d scheduler cases, including recovery, suspension, ring and device isolation\\n",count);
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    subprocess.run(['cc','-x','c','-Wall','-Werror','-fanalyzer','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
