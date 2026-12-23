from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
c=r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <errno.h>
typedef uint8_t u8;
typedef uint64_t u64;
#define module_param_named(...)
#define MODULE_PARM_DESC(...)
#define SZ_256M (1ULL<<28)
#define AMDGPU_GPU_PAGE_SIZE 4096
#define IS_ALIGNED(x,a) (!((x)&((a)-1)))
#define TTM_PL_VRAM 2
#define amdgpu_bo_size(b) ((b)->size)
#define amdgpu_gmc_vram_mc2pa(a,v) ((v)+(a)->bias)
#define min_t(t,x,y) ((x)<(y)?(x):(y))
#define dev_info(...)
#define wmb() ((void)0)
#define __iomem
#define memcpy_toio memcpy
#define memcpy_fromio(d,s,n) do {memcpy(d,s,n); if(corrupt)(d)[0]^=1;} while(0)
static int corrupt;
struct pci {unsigned vendor, device;};
struct amdgpu_device {struct pci *pdev;struct {u64 vram_start,vram_end,gart_start,gart_end;} gmc; u64 bias;};
struct resource {int mem_type;};
struct map {u8 *ptr;bool io;};
struct amdgpu_bo {struct {struct resource *resource;} tbo;u64 size;struct map kmap;};
static u8 *ttm_kmap_obj_virtual(struct map *m,bool *io){*io=m->io;return m->ptr;}
'''
c+=s[s.index('static unsigned int prime_local_fw;'):s.index('static int gfx_v10_0_cp_gfx_load_pfp_microcode(')]
c+='''
int main(void) {
 u8 src[259],dst[4096]={0};memset(src,0x55,sizeof(src));
 struct pci p={0x1002,0x13fd};
 u64 base=0x460000000ULL;
 struct amdgpu_device a={&p,{base,0x46fffffffULL,0,0x1fffffff},0};
 struct resource res={2};struct amdgpu_bo bo={{&res},4096,{dst,0}};
 for(prime_local_fw=0;prime_local_fw<4;prime_local_fw++){
 assert(gfx10_local_fw(&a,true)==(prime_local_fw==1||prime_local_fw==2));
 assert(gfx10_local_fw(&a,false)==(prime_local_fw==2));}
 prime_local_fw=2;p.device=0x13fe;assert(!gfx10_local_fw(&a,true));p.device=0x13fd;
 assert(!gfx10_copy_local_fw(&a,&bo,base,src,sizeof(src),"PFP")&&!memcmp(src,dst,sizeof(src)));
 bo.kmap.io=true;assert(!gfx10_copy_local_fw(&a,&bo,base,src,sizeof(src),"PFP"));
 corrupt=1;assert(gfx10_copy_local_fw(&a,&bo,base,src,sizeof(src),"PFP")==-EIO);
 assert(!gfx10_local_fw_valid(&a,&bo,base+1)&&!gfx10_local_fw_valid(&a,&bo,base-4096));
 assert(gfx10_local_fw_valid(&a,&bo,0x46ffff000ULL)&&!gfx10_local_fw_valid(&a,&bo,0x470000000ULL));
 a.bias=1;assert(!gfx10_local_fw_valid(&a,&bo,base));a.bias=0;
 res.mem_type=1;assert(!gfx10_local_fw_valid(&a,&bo,base));res.mem_type=2;
 a.gmc.gart_end=base;assert(!gfx10_local_fw_valid(&a,&bo,base));
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Local firmware modes, address bounds, domain, overlap, CPU and IO copies, error injection passed')
