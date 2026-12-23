from pathlib import Path
import lzma, struct, tempfile, subprocess
b=Path(__file__).resolve().parent
fw=lzma.open('/lib/firmware/amdgpu/cyan_skillfish2_pfp.bin.xz').read()
version,size,start,_,_,jt,n=struct.unpack_from('<7I',fw,16)
assert start+size<=len(fw) and (jt+n)*4<=size and n>0
words=struct.unpack_from(f'<{n}I',fw,start+jt*4)
print(f'PFP version={version:#x} offset={jt} size={n} dwords')
for rev in [84,87]:
    src=(Path((b/f'round{rev}-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
    i=src.index('		if (prime_tcc_bit_test || prime_tcc_window) {',src.index('static int gfx_v10_0_cp_gfx_load_pfp_microcode('))
    tail=src[i:src.index('\n}',i)+2]
    c=r'''
#include <assert.h>
#include <errno.h>
#include <stdint.h>
struct pci {unsigned device;} pci={0x13fd};
struct device {struct pci *pdev; struct {unsigned pfp_fw_version;} gfx;} dev={&pci,{VERSION}};
struct header {unsigned jt_size,jt_offset;} hdr={N,JT};
static unsigned data[JT+N]={[JT]=WORDS};
static int calls, writes, rc, window, prime_map_observe, prime_tcc_bit_test;
#define prime_ring_trial 1
#define prime_tcc_window window
#define gfx10_4700s_tcc_bit_test(a,t) (assert(window||prime_tcc_bit_test),++calls,rc)
#define gfx_v10_0_prime_4700s(a,t) (assert(!window&&!prime_tcc_bit_test),++calls,rc)
#define atom74_sample(...) ((void)0)
#define dev_info(...) ((void)0)
#define le32_to_cpup(p) (*(p))
#define mmCP_HYP_PFP_UCODE_ADDR 1
#define mmCP_HYP_PFP_UCODE_DATA 2
#define WREG32_SOC15(g,b,reg,v) check(reg,v)
static void check(unsigned reg,unsigned val){
 assert(writes<N+2);
 if(writes==0 || writes==N+1) assert(reg==1 && val==(writes?VERSION:0));
 else assert(reg==2 && val==data[JT+writes-1]);
 writes++;
}
static int loader(unsigned offset,uint64_t ic_addr){
 struct device *adev=&dev;
 struct header *pfp_hdr=&hdr;
 unsigned i,*fw_data=data;
 int r;
 {
''' .replace('WORDS',','.join(map(str,words)))
    c+=tail+r'''
int main(void){
 for(window=0;window<2;window++){
  calls=writes=rc=0;
  assert(loader(0,0)==0 && calls==1 && writes==((OLD && window)?0:N+2));
  for(int k=0;k<2;k++){
   calls=writes=0; rc=k?-ECANCELED:-ETIMEDOUT;
   assert(loader(0,0)==rc && calls==1 && !writes);
  }
 }
 window=1; rc=calls=writes=0;
 assert(loader(1,0)==-EINVAL && !calls && !writes);
 prime_tcc_bit_test=1; window=0; rc=-ECANCELED;
 assert(loader(0,0)==rc && calls==1 && !writes);
 prime_tcc_bit_test=0; rc=calls=0; prime_map_observe=1;
 assert(loader(0,0)==-ECANCELED && calls==1 && !writes);
}
'''
    with tempfile.TemporaryDirectory() as d:
        exe=d+'/test'
        subprocess.run(['cc','-Wall','-Werror',f'-DOLD={int(rev==84)}',f'-DN={n}',f'-DJT={jt}',f'-DVERSION={version}','-x','c','-','-o',exe],input=c,text=True,check=True)
        subprocess.run([exe],check=True)
    print(f'R{rev} window success: 1 prime, {0 if rev==84 else n+2} writes. Normal path and stop cases passed.')
