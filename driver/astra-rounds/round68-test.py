"""Compile the driver helper with fake MMIO seeded from the real board capture."""
import re,tempfile,subprocess
from pathlib import Path
b=Path(__file__).resolve().parent
amd=Path((b/'round68-build-dir.txt').read_text().strip())/'amd'
src=(amd/'amdgpu/mmhub_v2_0.c').read_text()
fn=src[src.index('static int mmhub_v2_0_13fd_sync_fb'):src.index('static int mmhub_v2_0_gart_enable')]
inc=amd/'include/asic_reg'
rows=(b/'round68-contexts.txt').read_text().splitlines()[1:]
assert len(rows)==3 and len(set(s.split(' ',2)[2] for s in rows))==1
values={int(a,16):int(v,16) for a,v in (kv.split('=') for kv in rows[0].split()[2:])}
assert all(values[0x1a6c0+i]==0x7ffe80 for i in range(16))
hdr=''
for name in ['mmhub/mmhub_2_0_0_offset.h','mmhub/mmhub_2_0_0_sh_mask.h','gc/gc_10_1_0_offset.h']:
    for line in (inc/name).read_text().splitlines():
        if line.startswith('#define ') and line.split()[1] in set(re.findall(r'\b(?:mmMM\w+|mmGCMC\w+|MMVM_CONTEXT0_CNTL__ENABLE_CONTEXT_MASK)\b',fn)):
            hdr+=line+'\n'
code=hdr+'''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
struct pci {unsigned vendor, device;};
struct amdgpu_device {struct pci *pdev; int in_s0ix,no_hw_access,rmmio,rmmio_size;
 struct {uint64_t fb_start,fb_end,gart_start,gart_end;} gmc;
 struct {uint64_t vram_base_offset;} vm_manager;};
static int mmhub_13fd_sync_fb,vf,pass,fail,writes;
static u32 regs[0x20000];
#define amdgpu_sriov_vf(a) vf
#define amdgpu_passthrough(a) pass
#define IP_VERSION(a,b,c) (((a)<<16)|((b)<<8)|(c))
#define GC_HWIP IP_VERSION(10,1,3)
#define MMHUB_HWIP IP_VERSION(2,0,3)
#define amdgpu_ip_version(a,b,i) (b)
#define GC 0x1260
#define MMHUB 0x1a000
#define SOC15_REG_OFFSET(h,i,r) ((h)+(r))
#define RREG32_SOC15(h,i,r) regs[(h)+(r)]
#define RREG32_SOC15_OFFSET(h,i,r,j) regs[(h)+(r)+(j)]
#define dev_info(dev,...) ((void)snprintf(NULL,0,__VA_ARGS__))
static void write_reg(unsigned addr,u32 v) {
 assert(addr==0x1a86c && v==0x460); writes++;
 if (!fail) regs[addr]=v;
}
#define WREG32_SOC15(h,i,r,v) write_reg((h)+(r),(v))
'''+fn+'''
int main(void) {
 struct pci p={0x1002,0x13fd};
 struct amdgpu_device a={&p,0,0,1,524288,{0x460000000ULL,0x46fffffffULL,0,0x1fffffff},{0x460000000ULL}};
''' + ''.join(f' regs[{k}]={v}U;\n' for k,v in values.items())+'''
#define run() mmhub_v2_0_13fd_sync_fb(&a)
 assert(run()==0 && !writes);
 mmhub_13fd_sync_fb=1; assert(run()==-EIO && !writes);
 regs[0x2980]=regs[0x296b]=0x460; regs[0x2981]=0x46f;
 p.device=0x13fe; assert(!run() && !writes); p.device=0x13fd;
 vf=1; assert(run()==-EINVAL); vf=0;
 pass=1; assert(run()==-EINVAL); pass=0;
 a.in_s0ix=1; assert(!run()); a.in_s0ix=0;
 a.gmc.gart_end=0x1000; assert(run()==-EINVAL); a.gmc.gart_end=0x1fffffff;
 regs[0x1a86c]=0x450; assert(run()==-EINVAL); regs[0x1a86c]=0;
 regs[0x1a857]=0x450; assert(run()==-EIO); regs[0x1a857]=0x460;
 regs[0x1a86d]=0x470; assert(run()==-EIO); regs[0x1a86d]=0x46f;
 for(unsigned i=0x1a6c0;i<=0x1a6cf;i++){
  regs[i]=1; assert(run()==-EBUSY);
  regs[i]=U32_MAX; assert(run()==-EBUSY);
  regs[i]=0x7ffe80;
 }
 assert(!writes);
 fail=1; assert(run()==-EIO && writes==1);
 fail=0; assert(!run() && writes==2 && regs[0x1a86c]==0x460);
 assert(!run() && writes==2);
 puts("PASS live unpowered state rejected, 16 active and 16 unavailable context cases, geometry, scope, readback failure, single correction and repeat");
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-x','c','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
