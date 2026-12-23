from pathlib import Path
import tempfile,subprocess,re
b=Path(__file__).resolve().parent
src=(Path((b/'round73-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static int gfx10_13fd_atom_link_trial('):src.index('static int gfx_v10_0_hw_init(',src.index('static int gfx10_13fd_atom_link_trial('))]
assert fn.count('WREG32(')==1
log=(b/'round72-run.log').read_text()
assert log.count('hdr277a=0x0 atom277b=0x0 misc=0xde03ff0 burst=0x20082008 credit=0x3f3f3f4f')==67
assert 'phase=after-golden status2=0x118008' in log
assert 'MMHUB base readback=0x460' in log
code=r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define AMDGPU_FW_LOAD_DIRECT 0
struct amdgpu_device {int no_hw_access,rmmio,rmmio_size,in_s0ix;
 struct {int load_type;} firmware;
 struct {struct {struct {struct {int ready;} sched;} ring;} kiq[1];} gfx;
 struct {uint64_t vram_start,vram_end;} gmc;};
int prime_atom_link_trial,prime_tcc_trial,prime_tcc_window,prime_tcc_bit_test,prime_map_observe,prime_gus_observe,prime_vm_mode,prime_gl2_mode,prime_local_fw,prime_pfp_pages;
int trace=1,profile=1,pass,fail,writes,drop;
u32 regs[0x20000];
#define gfx10_atom_trace_enabled(a) trace
#define gfx10_4700s_tcc_profile(a) profile
#define amdgpu_passthrough(a) pass
#define RREG32_SOC15(h,i,r) regs[0x2002]
#define RREG32(r) regs[r]
#define dev_err(d,...) ((void)snprintf(NULL,0,__VA_ARGS__))
#define dev_info(d,...) ((void)snprintf(NULL,0,__VA_ARGS__))
#define udelay(t) do { if (drop==1) regs[0x277b]=U32_MAX; } while(0)
#define usleep_range(a,b) do { if (drop==2) regs[0x277b]=0; } while(0)
static void WREG32(unsigned addr,u32 v) {
 assert(addr==0x277b && v==1); writes++;
 if(!fail)regs[addr]=v;
}
''' +fn+'''
int main(void){
 struct amdgpu_device a={.rmmio=1,.rmmio_size=524288,.gmc={0x460000000ULL,0x46fffffffULL}};
 regs[0x2002]=0x118008;
 regs[0x2980]=regs[0x296b]=regs[0x1a86c]=regs[0x1a857]=0x460;
 regs[0x2981]=regs[0x1a86d]=0x46f;
 regs[0x2702]=0xde03ff0;regs[0x2a0a]=0x20082008;regs[0x2afa]=0x3f3f3f4f;
#define run() gfx10_13fd_atom_link_trial(&a)
 assert(!run() && !writes);
 prime_atom_link_trial=1;
 unsigned addr[]={0x2002,0x2980,0x296b,0x1a86c,0x1a857,0x2981,0x1a86d,0x2702,0x2a0a,0x2afa,0x277a,0x277b};
 for(unsigned i=0;i<12;i++){
 u32 v=regs[addr[i]]; regs[addr[i]]=U32_MAX; assert(run()==-EIO && !writes);
 regs[addr[i]]=v^1;assert(run()==-EIO && !writes);regs[addr[i]]=v;
 }
 profile=0;assert(run()==-EINVAL);profile=1;
 trace=0;assert(run()==-EINVAL);trace=1;
 pass=1;assert(run()==-EINVAL);pass=0;
 a.gfx.kiq[0].ring.sched.ready=1;assert(run()==-EINVAL);a.gfx.kiq[0].ring.sched.ready=0;
 prime_tcc_trial=1;assert(run()==-EINVAL && !writes);prime_tcc_trial=0;
 drop=1;assert(run()==-EIO && !writes);drop=0;regs[0x277b]=0;
 fail=1; assert(run()==-EIO && writes==1);fail=0;
 drop=2;assert(run()==-EIO && writes==2); drop=0;
 assert(!run() && writes==3);assert(run()==-EIO && writes==3);
 puts("PASS 24 invalid register cases, disabled, profile, conflicts, second sample, rejected write, lost readback, one write and no retry");
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-x','c','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
