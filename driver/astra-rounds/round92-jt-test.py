from pathlib import Path
import tempfile,subprocess,lzma,struct
b=Path(__file__).resolve().parent
src=(Path((b/'round92-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index("static int gfx10_mec91_layout("):src.index("static int gfx_v10_0_mec_init(struct amdgpu_device *adev)\n{")]+src[src.index('static int gfx10_mec90_check('):src.index('static int gfx10_jt87_check(')]
c=r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32, __le32;
#define prime_kiq_trial 1
#define U32_MAX UINT32_MAX
struct gfx_firmware_header_v1_0 {struct {u32 pad[5],ucode_size_bytes,ucode_array_offset_bytes,crc;} header; u32 feature,jt_offset,jt_size;};
struct firmware {size_t size; const unsigned char *data;};
struct amdgpu_device {int unused;};
static unsigned char buf[300000];
static unsigned version,reg,writes,reads,mode,limit;
static u32 rd(u32 port) {
 if(port==1) return mode==4 && writes==1 ? 999 : reg;
 assert(port==2 && reg<limit);
 reads++;
 if(mode==8) return ((u32*)(buf+0x415b0))[reg];
 if(mode==9) return ((u32*)(buf+0x415b0))[64+(reg&63)];
 if(mode==10 && reg>=64) return ((u32*)(buf+0x415b0))[reg+64]^1;
 return mode==1 ? 0 : mode==2 ? U32_MAX : ((u32*)(buf+0x415b0))[64+reg++];
}
static void wr(u32 port,u32 val){
 assert(port==1); writes++;
 reg=(mode==3 && writes==97)?0:val;
}
#define le32_to_cpu(x) (x)
#define le32_to_cpup(p) (*(p))
#define RREG32_SOC15(g,b,r) ((r)==1?0x15000000:(r)==3?0x50000000:mode==5)
#define mmCP_ME_CNTL 1
#define mmCP_STAT 2
#define mmCP_MEC_CNTL 3
#define RREG32(r) rd(r)
#define WREG32(r,v) wr(r,v)
#define dev_info(dev,...) printf(__VA_ARGS__)
'''+fn+r'''
int main(void){
 struct firmware fw={fread(buf,1,sizeof buf,stdin),buf};
 assert(gfx10_mec91_layout(&fw)==0); fw.size--; assert(gfx10_mec91_layout(&fw)==-EINVAL); fw.size++;
 buf[0x110]^=1; assert(gfx10_mec91_layout(&fw)==-EINVAL); buf[0x110]^=1;
 version=((u32*)buf)[4]; limit=((u32*)buf)[10];
 for(mode=0;mode<11;mode++){
  reg=mode==6?999:version; writes=reads=0;
  fw.size=mode==7?256:sizeof buf;
  int rc=gfx10_mec90_check(NULL,"test",&fw,version,1,2);
  assert(rc==(mode>=8||mode==1||mode==2?-ENODATA:mode==3||mode==4||mode==6?-EIO:mode==5?-EBUSY:mode==7?-EINVAL:0));
  if(mode<5 && mode!=3) assert(reg==version);
  if(mode>=8) assert(reg==version && writes==97 && reads==96);
  if(mode>=5 && mode<=7) assert(!writes && !reads);
  if(mode==4) assert(writes==2 && !reads);
  if(mode==2) assert(writes==97 && reads==96);
  if(mode<2) assert(writes==97 && reads==96);
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 for name in ['mec','mec2']:
  fw=lzma.open('/lib/firmware/amdgpu/cyan_skillfish2_'+name+'.bin.xz').read()
  assert struct.unpack_from('<I',fw,24)[0]+4*struct.unpack_from('<I',fw,36)[0]==0x415b0
  logs=subprocess.check_output([exe],input=fw).decode().splitlines()
  assert 'direct=96' in logs[0] and 'zeros=96' in logs[1] and 'ones=96' in logs[2] and 'selected=0' in logs[4]
  assert 'direct=0' in logs[-3] and 'direct=64' in logs[-2] and 'direct=64' in logs[-1]
  print(name,'PASS matching, zero, all ones, restore failure, select failure, busy, wrong version, truncated image, shifted readback, 64-word wrap, corruption')
