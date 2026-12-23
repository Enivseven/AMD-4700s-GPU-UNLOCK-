from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef unsigned char u8;
struct amdgpu_device {int valid;};
struct amdgpu_bo {u64 size; u8 *kmap;};
static bool iomode,corrupt;
#define gfx10_local_fw_valid(a,b,c) ((a)->valid)
#define amdgpu_bo_size(b) ((b)->size)
#define AMDGPU_GPU_PAGE_SIZE 4096
#define IS_ALIGNED(a,b) (!((a)% (b)))
#define ttm_kmap_obj_virtual(ptr,io) (*(io)=iomode,*(ptr))
#define __iomem
#define memcpy_toio memcpy
#define memcpy_fromio(a,b,n) do {memcpy(a,b,n);if(corrupt)(a)[0]^=1;}while(0)
#define wmb()
#define min_t(t,a,b) ((a)<(b)?(a):(b))
#define dev_info(...)
'''
c+=s[s.index('static int gfx10_copy_local_fw('):s.index('static bool prime_map_observe;')]
c+="""
int main(void){
 static u8 buf[400000],src[263168];
 struct amdgpu_device a={1};struct amdgpu_bo b={sizeof(buf),buf};
 memset(src,0x55,sizeof(src));
 for(unsigned mode=0;mode<2;mode++)for(unsigned pages=0;pages<=21;pages++){
 iomode=mode;unsigned off=pages*4096;memset(buf,0x22,sizeof(buf));
 assert(!gfx10_copy_local_fw(&a,&b,0,off,src,sizeof(src),"PFP"));
 assert(!memcmp(buf+off,src,sizeof(src)));
 for(unsigned k=0;k<off;k++)assert(buf[k]==0x22);
 for(unsigned k=off+sizeof(src);k<sizeof(buf);k++)assert(buf[k]==0x22);
 }
 assert(gfx10_copy_local_fw(&a,&b,0,1,src,sizeof(src),"PFP")==-ERANGE);
 assert(gfx10_copy_local_fw(&a,&b,0,0xfffff000u,src,sizeof(src),"PFP")==-ERANGE);
 corrupt=true;assert(gfx10_copy_local_fw(&a,&b,0,4096,src,sizeof(src),"PFP")==-EIO);
}
"""
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('44 offset copies, guard bytes, misalignment, overflow and corruption checks passed')
