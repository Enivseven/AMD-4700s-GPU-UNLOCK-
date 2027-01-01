from pathlib import Path
import tempfile,subprocess,sys
s=(Path(sys.argv[1])/'amdgpu_ids.c').read_text().split('int amdgpu_vmid_grab(',1)[1]
g=s[s.index('bool native204'):s.index('mutex_lock(&id_mgr->lock);')]
f=s[s.index('if (native204) {'):s.index('job->gds_switch_needed =')]
assert s.index('bool native204')<s.index('amdgpu_vmid_grab_idle(')
assert s.index('if (native204) {')<s.index('id->flushed_updates =')
code='''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <limits.h>
#define AMDGPU_GFXHUB(x) (x)
#define AMDGPU_PTE_VALID 1ULL
#define AMDGPU_BO_INVALID_OFFSET LONG_MAX
#define native199_binding(x) binding
#define compute122_active(x) active
#define dev_err_ratelimited(...) ((void)0)
#define dev_info_ratelimited(...) ((void)0)
struct job { uint64_t vm_pd_addr; bool vm_needs_flush; };
struct pci {unsigned device;};
struct dev {struct pci *pdev;};
static int grab(struct job *job, struct dev *adev, bool binding, bool active, unsigned vmhub){
''' + g+f + '''
return 0;
}
int main(void){
 for(int i=0;i<32;i++){
  struct pci p={i&1?0x13fd:0x13fe};
  struct dev d={&p};
  bool target=(i&15)==15;
  uint64_t roots[]={0,4096,4097,LONG_MAX};
  for(int n=0;n<4;n++){
   struct job j={roots[n],i&16};
   int r=grab(&j,&d,i&2,i&4,!(i&8));
   assert(r==((target&&n!=2)?-EIO:0));
   assert(j.vm_needs_flush==((target&&n==2)||!!(i&16)));
   assert(j.vm_pd_addr==roots[n]);
  }
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/check'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-o',exe,'-'],input=code,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS 128 combinations of VM roots, binding, device, hub, activity and prior flush state')
