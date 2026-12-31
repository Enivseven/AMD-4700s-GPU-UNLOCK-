"""Compile the driver's GTT copy and JT upload statements against guarded buffers."""
from pathlib import Path
import lzma, struct, subprocess, sys, tempfile
src=Path(sys.argv[1]).read_text()
def section(s,a,b):
    i=s.index(a)
    return s[i:s.index(b,i)]
for e in ('pfp','ce','me'):
    raw=lzma.open('/lib/firmware/amdgpu/cyan_skillfish2_'+e+'.bin.xz').read()
    ver,size,start,_,_,jt,n=struct.unpack_from('<7I',raw,16)
    assert len(raw)==start+size and start==256 and jt==65536 and size==512+4*(jt+n)
    fun=section(src,'static int gfx_v10_0_cp_gfx_load_'+e+'_microcode(', '\n}')
    init=section(fun,'fw_data = (const __le32 *)','\n\n')
    copy=section(fun,'memcpy(adev->gfx.'+e+'.'+e+'_fw_ptr','\n\n')
    upload=section(fun,'WREG32_SOC15(GC, 0, mmCP_HYP_'+e.upper()+'_UCODE_ADDR, 0);','adev->gfx.'+e+'_fw_version);')+'adev->gfx.'+e+'_fw_version);'
    c=r"""
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t __le32, u32;
typedef uint8_t u8;
#define le32_to_cpu(x) (x)
#define le32_to_cpup(p) (*(p))
#define gfx10_cyan187(a) enabled
#define mmCP_HYP_ENGINE_UCODE_ADDR 1
#define mmCP_HYP_ENGINE_UCODE_DATA 2
#define WREG32_SOC15(g,b,reg,v) check(reg,v)
struct fw {unsigned char data[SIZE+256];} image;
struct header {struct {u32 ucode_array_offset_bytes,ucode_size_bytes;} header; u32 jt_offset,jt_size;};
static unsigned char dst[SIZE+32];
struct device {struct {struct fw *engine_fw; unsigned engine_fw_version; struct {void *engine_fw_ptr;} engine;} gfx;};
static unsigned writes,enabled;
static void check(unsigned reg, unsigned v){
    u32 expected;
    if(writes==0 || writes==N+1) assert(reg==1 && v==(writes?VERSION:0));
    else {
        assert(writes<=N && reg==2);
        memcpy(&expected,image.data+(enabled?512:256)+0x40000+4*(writes-1),4);
        assert(expected==v);
    }
    writes++;
}
int main(void){
    struct device dev={{&image,VERSION,{dst+16}}},*adev=&dev;
    struct header hdr={{256,SIZE},65536,N},*engine_hdr=&hdr;
    const __le32 *fw_data;
    unsigned fw_size,i;
    assert(fread(&image,1,sizeof image,stdin)==sizeof image);
    for(enabled=0;enabled<=1;enabled++){
        writes=0;
        memset(dst,0xa5,sizeof dst);
        INIT
        COPY
        UPLOAD
        assert(writes==N+2);
        assert(fw_size==SIZE-(enabled?512:0));
        assert(!memcmp(dst+16,image.data+(enabled?512:256),fw_size));
        for(i=fw_size;i<SIZE;i++) assert(dst[16+i]==0);
        for(i=0;i<16;i++) assert(dst[i]==0xa5 && dst[16+SIZE+i]==0xa5);
    }
}
""".replace('ENGINE',e.upper()).replace('engine',e).replace('INIT',init).replace('COPY',copy).replace('UPLOAD',upload)
    with tempfile.TemporaryDirectory() as d:
        exe=d+'/test'
        subprocess.run(['cc','-O2','-Wall','-Werror','-fno-strict-aliasing',f'-DN={n}',f'-DSIZE={size}',f'-DVERSION={ver}','-x','c','-','-o',exe],input=c,text=True,check=True)
        subprocess.run([exe],input=raw,check=True)
    print(e,'both paths passed, corrected bytes',size-512,'table words',n,'zero tail and guards verified')
