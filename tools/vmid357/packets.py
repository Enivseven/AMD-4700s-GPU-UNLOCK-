"""Host test of both ring emitters. Stub side effects and retain control words."""
from pathlib import Path
import tempfile,re,subprocess,sys
src=Path(sys.argv[1])
s=(src/'gfx_v10_0.c').read_text()
hdr=(src/'soc15d.h').read_text()
job=(src/'amdgpu_job.h').read_text()
def extract(name):
 start=s.index('static void gfx_v10_0_ring_emit_ib_'+name+'(')
 return s[start:s.index('\n}',start)+2]
def macro(s,name):
 lines=re.findall(r'^#define\s+'+name+r'\b.*$',s,re.M)
 assert len(lines)==1
 return lines[0]
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
struct amdgpu_job {unsigned vmid;};
struct amdgpu_ib {u32 flags,length_dw;uint64_t gpu_addr;};
struct pci {unsigned device;};
struct device {struct pci *pdev;struct {bool mcbp;} gfx; struct {u32 gds_compute_max_wave_id;} gds;};
struct amdgpu_ring {struct device *adev;};
static unsigned words, observed __attribute__((unused)), count;
static u32 out[16];
#define native199_binding(a) true
#define native357_emit(r,w) do {observed=(w);count++;} while(0)
#define AMDGPU_IB_FLAG_CE 1
#define AMDGPU_IB_FLAG_PREEMPT 2
#define AMDGPU_IB_PREEMPTED 4
#define AMDGPU_IB_FLAG_RESET_GDS_MAX_WAVE_ID 8
#define BUG_ON(x) assert(!(x))
#define amdgpu_ring_write(r,x) (out[words++]=(x))
#define PACKET3(...) 0
#define gfx_v10_0_ring_emit_de_meta(...) ((void)0)
#define lower_32_bits(a) ((u32)(a))
#define upper_32_bits(a) ((u32)((a)>>32))
#define mmGDS_COMPUTE_MAX_WAVE_ID 0
'''+'\n'.join([macro(job,'AMDGPU_JOB_GET_VMID')]+[macro(hdr,'INDIRECT_BUFFER_'+n) for n in ('VALID','PRE_ENB','PRE_RESUME')])+'\n'+extract('gfx')+'\n'+extract('compute')+r'''
int main(void){
 struct pci p={0x13fd};struct device d={&p,{true}};struct amdgpu_ring r={&d};
 unsigned cases=0;
 for(unsigned id=0;id<16;id++)
 for(unsigned engine=0;engine<2;engine++)
 for(unsigned flags=0;flags<8;flags++)
 for(unsigned bit=0;bit<=20;bit++){
   unsigned len=bit ? (1U<<bit)-1 : 16;
   struct amdgpu_job j={id};
   struct amdgpu_ib ib={flags&3,len,0};
   words=count=0;
   if(engine) gfx_v10_0_ring_emit_ib_compute(&r,&j,&ib,flags&4);
   else gfx_v10_0_ring_emit_ib_gfx(&r,&j,&ib,flags&4);
   assert(words==4);
   assert(((out[3]>>24)&15)==id && (out[3]&0xfffff)==len);
#ifdef TRACKED
   assert(count==(id!=0) && (!id || observed==out[3]));
#endif
   cases++;
 }
 printf("PASS %u host control encodings\n",cases);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'check'
 flags=['-DTRACKED'] if 'native357_emit(ring, control)' in s else []
 subprocess.run(['cc','-Wall','-Werror','-std=c11',*flags,'-x','c','-','-o',str(exe)],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
