from pathlib import Path
import tempfile,subprocess
b=Path(__file__).resolve().parent
src=(Path((b/'round67-build-dir.txt').read_text().strip())/'amd/amdgpu/amdgpu_device.c').read_text()
guard=src[src.index('static bool amdgpu_13fd_file_profile'):src.index('static uint32_t amdgpu_device_get_vbios_flags(')]
call=src[src.index('\tif (ipd_13fd_stop_after_early && adev->pdev->vendor'):src.index('\t/*\n\t * No need to remove conflicting FBs',src.index('r = amdgpu_device_ip_early_init(adev);'))]
skip=src[src.index('\tif (ipd_13fd_stop_after_early && amdgpu_13fd_file_profile(adev)) {',src.index('no initialized GPU to reset')):src.index('\tif ((adev->flags & AMD_IS_APU)',src.index('no initialized GPU to reset'))]
assert 'WREG' not in guard
code='''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#include <errno.h>
#include <stdio.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
struct pci {int vendor,device;};
struct amdgpu_device {struct pci *pdev; int no_hw_access,rmmio,rmmio_size;};
static int ipd_13fd_no_vbios=1, amdgpu_discovery=2, ipd_13fd_stop_after_early=1;
static int vf,pass,early,fail,reads,change;
static u32 regs[0x3000];
static u32 RREG32(unsigned x) { reads++; return regs[x]; }
#define dev_info(dev,...) ((void)snprintf(NULL,0,__VA_ARGS__))
#define amdgpu_sriov_vf(a) vf
#define amdgpu_passthrough(a) pass
static int amdgpu_device_ip_early_init(struct amdgpu_device *a){
 early++;
 if(change)regs[0x2980]=0x460;
 return fail;
}
''' +guard+'''
static int cleanup(struct amdgpu_device *adev){
''' + skip + '''
 return 1;
}
static int test(struct amdgpu_device *adev){
 int r;
 reads=early=0;
''' +call+'''
 return 0;
}
int main(void){
 struct pci p={0x1002,0x13fd}; struct amdgpu_device a={&p,0,1,524288};
 regs[0xde3]=256; regs[0x2980]=U32_MAX; regs[0x2002]=0x118008;
 assert(test(&a)==-EIO && reads==6 && early==1);
 change=1; assert(test(&a)==-ECANCELED && reads==10);
 assert(test(&a)==-ECANCELED && reads==14);
 regs[0x2002]=U32_MAX; assert(test(&a)==-EIO && reads==6);
 regs[0x2002]=0; regs[0x2980]=0; change=0; assert(test(&a)==-EIO && reads==6);
 regs[0x2002]=1; regs[0xde3]=512; assert(test(&a)==-EIO && reads==6);
 vf=1; assert(test(&a)==-ENODEV && !early && !reads);
 vf=0; pass=1; assert(test(&a)==-ENODEV && !reads);
 pass=0; a.rmmio_size=4096; assert(test(&a)==-ENODEV && !reads);
 a.rmmio_size=524288; fail=-EINVAL; assert(test(&a)==-EINVAL && early && reads==3);
 fail=0; amdgpu_discovery=-1; assert(test(&a)==-EINVAL && !early && !reads);
 p.device=0x13fe; assert(!test(&a) && early && !reads);
 p.device=0x13fd; ipd_13fd_stop_after_early=0; assert(!test(&a) && early && !reads);
 amdgpu_discovery=2;
 assert(cleanup(&a)==1);
 ipd_13fd_stop_after_early=1; assert(!cleanup(&a));
 p.device=0x13fe; assert(cleanup(&a)==1);
 p.device=0x13fd; p.vendor=0x10de; assert(cleanup(&a)==1);
 p.vendor=0x1002; ipd_13fd_no_vbios=0; assert(cleanup(&a)==1);
 ipd_13fd_no_vbios=1; amdgpu_discovery=-1; assert(cleanup(&a)==1);
 puts("PASS 13 simulated early-init and 6 reset-selection cases");
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-x','c','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
