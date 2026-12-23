"""Run from the patched amdgpu source directory. C mocks only, no device access."""
from pathlib import Path
import tempfile
import subprocess

def function(path, name):
    s = Path(path).read_text()
    i = s.index(' '+name+'(')
    return s[s.rfind('\n',0,i)+1:s.index('\n}',i)+2]+'\n'

gmc='gmc_v10_0.c'
s=Path(gmc).read_text()
code=r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <errno.h>
#include "../include/asic_reg/gc/gc_10_1_0_offset.h"
#include "../include/asic_reg/gc/gc_10_1_0_sh_mask.h"
typedef uint32_t u32;
typedef uint64_t u64;
#define unlikely(x) (x)
#define min(x,y) ((x)<(y)?(x):(y))
#define max(x,y) ((x)>(y)?(x):(y))
#define ALIGN(x,y) (((x)+(y)-1)&~((y)-1))
#define IS_ALIGNED(x,y) (!((x)&((y)-1)))
#define BUG_ON(x) assert(!(x))
#define SZ_1M 0x100000ULL
#define SZ_256M (SZ_1M*256)
#define DMA_BIT_MASK(x) ((1ULL<<(x))-1)
#define AMDGPU_GPU_PAGE_SIZE 4096
#define AMDGPU_GMC_HOLE_START 0x800000000000ULL
#define AMDGPU_PDE_PTE (1ULL<<54)
#define AMDGPU_PTE_SYSTEM 2
#define AMDGPU_VM_PDB1 2
#define AMDGPU_VM_PDB0 1
#define AMDGPU_PDE_BFS(n) ((u64)(n)<<59)
#define AMDGPU_PTE_TF (1ULL<<56)
#define AMD_IS_APU 1
#define TTM_PL_VRAM 2
#define CONFIG_X86_64 1
#define IS_ENABLED(x) (x)
#define BIT(n) (1U<<(n))
#define U32_MAX UINT32_MAX
#define IP_VERSION(a,b,c) (((a)<<16)|((b)<<8)|(c))
#define amdgpu_ip_version(a,b,c) IP_VERSION(10,1,3)
#define amdgpu_sriov_vf(a) 0
#define amdgpu_passthrough(a) 0
#define amdgpu_device_resize_fb_bar(a) 0
#define REGION_DISJOINT 0
#define region_intersects(a,b,c,d) ram
#define pci_resource_start(p,i) 0xdead0000
#define pci_resource_len(p,i) 0x1000
#define amdgpu_bo_gpu_offset(b) ((b)->start)
#define amdgpu_bo_size(b) ((b)->size)
#define amdgpu_gmc_agp_location(a,m) assert(0)
#define dev_err(...) ((void)0)
#define dev_warn(...) ((void)0)
#define dev_info(...) ((void)0)
#define dev_err_ratelimited(...) ((void)0)
#define REG_GET_FIELD(v,m,f) (((v)&m##__##f##_MASK)>>m##__##f##__SHIFT)
#define WREG32_SOC15(g,i,r,v) (regs[r]=(v))
#define RREG32_SOC15(g,i,r) (delay?UINT32_MAX:(wrong?0:regs[r]))
#define usleep_range(lo,hi) udelay(lo)
#define udelay(t) do { if(delay)delay--; } while(0)
static u32 regs[0x2000], delay, wrong, reads, nb, ram;
static const u64 four_gb=1ULL<<32;
static int amdgpu_gart_size=-1,amdgpu_agp,amdgpu_vis_vram_limit;
static u32 amdgpu_vram_limit=UINT32_MAX;
static bool ipd_13fd_stop_on_invalid_vram;
enum amdgpu_gart_placement { AMDGPU_GART_PLACEMENT_LOW, AMDGPU_GART_PLACEMENT_HIGH, AMDGPU_GART_PLACEMENT_BEST_FIT };
struct pci { u32 vendor,device; };
struct resource { int mem_type; };
struct amdgpu_bo { struct {struct resource *resource;} tbo; u64 start,size; };
struct amdgpu_gmc {
 u64 mc_mask,mc_vram_size,real_vram_size,visible_vram_size,aper_base,aper_size;
 u64 vram_start,vram_end,fb_start,fb_end,gart_start,gart_end,gart_size,agp_start,agp_end,agp_size;
 struct {u64 physical_node_id,node_segment_size,num_physical_nodes;} xgmi;
 bool translate_further;
};
struct amdgpu_device;
struct callbacks { u32 (*get_memsize)(struct amdgpu_device*); u64 (*get_fb_location)(struct amdgpu_device*),(*get_mc_fb_offset)(struct amdgpu_device*); };
struct amdgpu_device { struct pci *pdev; u32 flags; struct amdgpu_gmc gmc;
 struct {struct amdgpu_bo *robj; u64 gpu_addr;} mem_scratch;
 struct {u64 vram_base_offset;} vm_manager;
 struct {struct callbacks *funcs;} nbio,gfxhub;
 struct {struct amdgpu_bo *bo;u64 table_size;} gart;
};
static u32 getsize(struct amdgpu_device *a){return nb;}
static u64 bad(struct amdgpu_device *a){reads++;return 0xffffffff000000ULL;}
'''
code+=s[s.index('#define GMC_4700S_BASE'):s.index('static bool ipd_13fd_stop')]
for name in ['amdgpu_gmc_set_agp_default','amdgpu_gmc_vram_location','amdgpu_gmc_gart_location','amdgpu_gmc_vram_mc2pa']:
    code+=function('amdgpu_gmc.c', name)
for name in ['gmc_v10_0_vram_gtt_location','gmc_v10_0_4700s_geometry_valid','gmc_v10_0_mc_init','gmc_v10_0_4700s_check_root','gmc_v10_0_get_vm_pde']:
    code+=function(gmc,name)
code+=function('gfxhub_v2_0.c','gfxhub_v2_0_4700s_init_fb')
for name, token in [('ack_ready','BIT(vmid)'),('sem_ready','0x1')]:
    cond=next(line.strip()[4:-1] for line in s.splitlines() if 'if ((tmp & '+token+') && (tmp != U32_MAX' in line)
    code+='static bool '+name+'(struct amdgpu_device *adev,u32 tmp,u32 vmid){return '+cond+';}\n'
code+=''' 
int main(void){
 struct pci p={0x1002,0x13fd};
 struct callbacks cb={getsize,bad,bad};
 struct resource res={TTM_PL_VRAM};
 struct amdgpu_bo bo={{&res},0x46fe00000ULL, SZ_1M};
 struct amdgpu_device a={.pdev=&p,.flags=AMD_IS_APU,.nbio={&cb},.gfxhub={&cb},.gart={&bo,SZ_1M}};
 a.mem_scratch.robj=&bo; a.mem_scratch.gpu_addr=0x460001000ULL;
 a.gmc.mc_mask=DMA_BIT_MASK(48);
 assert(!ack_ready(&a,U32_MAX,0)&&!sem_ready(&a,U32_MAX,0));
 assert(!ack_ready(&a,0x10000,0)&&ack_ready(&a,0x10001,0)&&sem_ready(&a,1,0));
 nb=256;
 assert(!gmc_v10_0_mc_init(&a) && !reads);
 assert(a.gmc.vram_start==0x460000000ULL && a.gmc.vram_end==0x46fffffffULL);
 assert(a.gmc.gart_start==0 && a.gmc.gart_end==0x1fffffff);
 assert(!gmc_v10_0_4700s_check_root(&a));
 a.mem_scratch.gpu_addr=0x470000000ULL;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);
 a.mem_scratch.gpu_addr=0x460000001ULL;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);
 a.mem_scratch.gpu_addr=0x46ffff000ULL;assert(!gmc_v10_0_4700s_check_root(&a));
 a.mem_scratch.robj=NULL;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);a.mem_scratch.robj=&bo;
 u64 addr=bo.start, flags=1;
 gmc_v10_0_get_vm_pde(&a,-1,&addr,&flags); assert(addr==bo.start && flags==1);
 addr=0x12345000; flags=3; gmc_v10_0_get_vm_pde(&a,1,&addr,&flags); assert(addr==0x12345000 && flags==3);
 addr=0xffffffff000000ULL; flags=3; gmc_v10_0_get_vm_pde(&a,1,&addr,&flags); assert(!addr && !flags);
 addr=0x1001;flags=1;gmc_v10_0_get_vm_pde(&a,1,&addr,&flags);assert(!addr&&!flags);
 addr=0;flags=AMDGPU_PDE_PTE;gmc_v10_0_get_vm_pde(&a,1,&addr,&flags);assert(!addr && flags==AMDGPU_PDE_PTE);
 a.vm_manager.vram_base_offset=0xffffffff000000ULL;
 assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);
 assert(!gmc_v10_0_mc_init(&a));
 a.gmc.vram_start=0xffffff000000ULL;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);
 assert(!gmc_v10_0_mc_init(&a));
 bo.start=0x46ff80000ULL;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);
 bo.start=0x46fe00001ULL;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);
 bo.start=0x46fe00000ULL;res.mem_type=1;assert(gmc_v10_0_4700s_check_root(&a)==-EINVAL);res.mem_type=2;
 ram=1;assert(gmc_v10_0_mc_init(&a)==-EINVAL);ram=0;
 nb=128;assert(gmc_v10_0_mc_init(&a)==-EINVAL);
 nb=UINT32_MAX;ipd_13fd_stop_on_invalid_vram=true;assert(gmc_v10_0_mc_init(&a)==-ENODEV);
 ipd_13fd_stop_on_invalid_vram=false;assert(!gmc_v10_0_mc_init(&a));nb=0;assert(!gmc_v10_0_mc_init(&a));
 assert(!reads && a.gmc.mc_vram_size==SZ_256M);
 assert(!gfxhub_v2_0_4700s_init_fb(&a) && regs[0x1720]==0x460 && regs[0x1721]==0x46f && regs[0x170b]==0x460);
 delay=5;assert(!gfxhub_v2_0_4700s_init_fb(&a));regs[0x1720]=123;delay=101;assert(gfxhub_v2_0_4700s_init_fb(&a)==-EIO && regs[0x1720]==123);
 delay=0;wrong=1;assert(gfxhub_v2_0_4700s_init_fb(&a)==-EIO);
 nb=256;p.device=0x13fe;assert(!gmc_v10_0_mc_init(&a)&&reads==3);
 assert(ack_ready(&a,U32_MAX,0)&&sem_ready(&a,U32_MAX,0));
 puts("Cold geometry, GART and scratch bounds, system and local PDEs, FB readback, and generic path passed");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'test'
    subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
