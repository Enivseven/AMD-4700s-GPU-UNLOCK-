from pathlib import Path
import tempfile,subprocess,sys
d=Path(sys.argv[1])
s=(d/'amdgpu_ids.c').read_text()
a=s.index('if (prime_low_ids205 &&')
pool=s[a:s.index('/* skip over VMID 0',a)]
s=(d/'amdgpu_drv.c').read_text()
exitcheck=s[s.index('static void native205_check_exit'):s.index('static int amdgpu_flush(')]
assert s.index('native205_check_exit(adev,') < s.index('native199_defer(f,')
code='''
#include <stdbool.h>
#include <assert.h>
#include <stdint.h>
struct dma_resv { bool done; };
struct pci {unsigned device;};
struct amdgpu_device {struct pci *pdev; bool bound,active; struct {int gfx_ring[1],compute_ring[1];} gfx;};
struct mgr {unsigned num_ids;};
static int events, native198_fault;
#define native199_binding(a) ((a)->bound)
#define compute122_active(a) ((a)->active)
#define dma_resv_test_signaled(r,u) ((r)->done)
#define AMDGPU_GFXHUB(x) (x)
#define dev_info(...) ((void)0)
#define dev_err(...) ((void)0)
static int atomic_xchg(int *a,int b){int x=*a; *a=b; return x;}
static void native205_progress(int *r){events++;}
static void limit(struct amdgpu_device *adev,struct mgr *id_mgr,int i,bool prime_low_ids205){
''' +pool+'}\n'+exitcheck+'''
int main(void){
 for(unsigned n=0;n<64;n++){
  struct pci p={n&1?0x13fd:0x13fe};
  struct amdgpu_device d={.pdev=&p,.bound=n&2,.active=n&4};
  struct dma_resv r={n&8};
  for(unsigned k=1;k<=16;k++){
   struct mgr m={k};limit(&d,&m,!!(n&16),n&32);
   assert(m.num_ids==(((n&51)==35&&k>4)?4:k));
  }
  for(int t=-1;t<=1;t++){
   events=native198_fault=0;
   native205_check_exit(&d,&r,t);
   assert(native198_fault==((n&15)==7&&t<=0));
   assert(events==2*native198_fault);
   int saved=native198_fault;
   native205_check_exit(&d,&r,1);
   assert(native198_fault==saved);
  }
 }
}
'''
with tempfile.TemporaryDirectory() as tmp:
 exe=tmp+'/test'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-o',exe,'-'],input=code,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS 1024 pool cases and 192 exit cases')
