from pathlib import Path as P
from tempfile import TemporaryDirectory
import subprocess as sp
tree=P(P('build-dir.txt').read_text().strip())/'amd/amdgpu'
src=(tree/'amdgpu_ib.c').read_text()
gfx=(tree/'gfx_v10_0.c').read_text()
def extract(text,k):
 a=text.index(k)
 return text[a:text.index('\n}',a)+2]
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_job { int vm_needs_flush, vmid, preamble_status, preemption_status; };
static bool prime_reuse481;
struct dev {struct {int mcbp;} gfx;};
struct amdgpu_ring {struct dev *adev;};
#define amdgpu_sriov_vf(x) false
#define gfx_v10_0_ring_emit_ce_meta(x,y) assert(0)
#define PACKET3(x,y) 17
static u32 out[3],pos;
#define amdgpu_ring_write(r,x) (out[pos++]=(x))
'''
c+='\n'.join(l for l in (tree/'amdgpu_job.h').read_text().splitlines() if l.startswith(('#define AMDGPU_PREAMBLE_IB_PRESENT','#define AMDGPU_HAVE_CTX_SWITCH','#define AMDGPU_IB_PREEMPTED')))
c+='\n'+extract(src,'static bool native481_reuse(')+'\n'+extract(gfx,'static void gfx_v10_0_ring_emit_cntxcntl(')
c+=r'''
int main(void){
 struct dev dev={0};
 struct amdgpu_ring q={&dev},*ring=&q;
 int hit=0;
 for(unsigned i=0;i<1024;i++){
  prime_reuse481=i&1;
  bool tagged_same481=i&2,need_pipe_sync=i&4;
  u64 fence_ctx=i&8;
  struct amdgpu_job j={!!(i&16),(i>>5)&3,(i>>7)&3,(i&512)?8:0},*job=&j;
  bool reuse481;
  u32 status=AMDGPU_HAVE_CTX_SWITCH|j.preamble_status|j.preemption_status;
  pos=0;
'''
a=src.index('reuse481 = native481_reuse(')
c+=src[a:src.index(';',src.index('amdgpu_ring_emit_cntxcntl(ring, reuse481',a))+1].replace('amdgpu_ring_emit_cntxcntl','gfx_v10_0_ring_emit_cntxcntl')
c+=r'''
  assert(reuse481==(i==191));
  hit+=reuse481;
  assert(pos==3 && out[0]==17 && !out[2]);
  assert(out[1]==(reuse481?0x80000000u:(j.preamble_status&1?0x91018003u:0x81018003u)));
 }
 assert(!native481_reuse(true,true,1,0));
 assert(hit==1);
 puts("PASS 1024 combinations plus NULL, expected CONTEXT_CONTROL word");
}
'''
with TemporaryDirectory() as d:
 exe=d+'/test'
 sp.run(['cc','-x','c','-Wall','-Werror','-o',exe,'-'],input=c,text=True,check=True)
 sp.run([exe],check=True)
