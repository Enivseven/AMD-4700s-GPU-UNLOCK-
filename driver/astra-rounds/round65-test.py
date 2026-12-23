"""Compile the edited PRIME loop and discovery sampler with fake MMIO."""
from pathlib import Path
import tempfile,subprocess
b=Path(__file__).resolve().parent
d=Path((b/'round65-build-dir.txt').read_text().strip())/'amd/amdgpu'
g=(d/'gfx_v10_0.c').read_text()
a=(d/'amdgpu_discovery.c').read_text()
start=g.index('\top = RREG32_SOC15(GC, 0, mmCP_PFP_IC_OP_CNTL);',g.index('gfx10_ea_link_sample(adev, link, 1);'))
poll=g[start:g.index('\tif (measure)',start)]
sample=a[a.index('static void ipd_13fd_link_sample'):a.index('static int amdgpu_discovery_read_binary_from_mem')]
assert 'WREG' not in sample and 'U32_MAX' in sample
code=r'''
#include <stdint.h>
#include <stdio.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
struct amdgpu_device {unsigned rmmio_size; bool passthrough;};
static unsigned regs[0x3000], reads, writes, seq[4], idx;
static char logmsg[400];
#define RREG32(addr) (reads++,regs[addr])
#define dev_info(dev,...) snprintf(logmsg,sizeof(logmsg),__VA_ARGS__)
#define amdgpu_passthrough(a) ((a)->passthrough)
#define RREG32_SOC15(ip,inst,reg) seq[idx++]
#define WREG32_SOC15(ip,inst,reg,v) do { assert((v)!=U32_MAX); writes++; } while(0)
#define REG_GET_FIELD(v,reg,f) (((v)>>5)&1)
#define REG_SET_FIELD(v,reg,f,x) ((v)|16)
#define udelay(x) ((void)0)
''' + sample + '''
static int run(unsigned timeout) {
 u32 op; unsigned i; bool primed; idx=writes=0;
''' + poll + '''
 return op==U32_MAX ? -1 : primed;
}
int main(void){
 struct amdgpu_device d={0x80000,false};
 seq[0]=U32_MAX; assert(run(3)==-1 && !writes);
 seq[0]=2; seq[1]=U32_MAX; assert(run(3)==-1 && writes==1);
 seq[1]=seq[2]=seq[3]=2; assert(run(3)==0 && idx==4);
 seq[3]=34; assert(run(3)==1 && idx==4);
 seq[1]=34; assert(run(3)==1 && idx==2);
 seq[1]=2; seq[2]=U32_MAX; assert(run(3)==-1 && idx==3);
 ipd_13fd_link_sample(&d,1); assert(reads==2 && strstr(logmsg,"unavailable"));
 regs[0x2980]=U32_MAX; regs[0x2002]=0x118008;
 ipd_13fd_link_sample(&d,1); assert(reads==4 && strstr(logmsg,"unavailable"));
 regs[0x2980]=0x460; regs[0x277b]=U32_MAX;
 ipd_13fd_link_sample(&d,1); assert(reads==10 && strstr(logmsg,"incomplete"));
 regs[0x277b]=1; ipd_13fd_link_sample(&d,1);
 assert(reads==16 && strstr(logmsg,"gc=sampled") && strstr(logmsg,"atom277b=0x1"));
 d.passthrough=true; ipd_13fd_link_sample(&d,1); assert(reads==16);
 d.passthrough=false; d.rmmio_size=4096; ipd_13fd_link_sample(&d,1); assert(reads==16);
 puts("PASS 6 PRIME cases and 6 early GC sampling cases");
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-x','c','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
