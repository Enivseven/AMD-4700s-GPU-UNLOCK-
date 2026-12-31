"""Compile the local firmware staging helper with a checked mock I/O destination."""
from pathlib import Path
import subprocess,sys,tempfile
s=Path(sys.argv[1]).read_text()
i=s.index('static int gfx10_stage188(')
helper=s[i:s.index('\n}',i)+2]
c=r"""
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
typedef uint64_t u64;
struct amdgpu_device {int cyan;};
struct amdgpu_bo {int unused;};
static unsigned prime_local_fw=2, failed, copied, flushed, len;
static unsigned char image[0x40200];
#define gfx10_cyan187(a) ((a)->cyan)
#define kvzalloc(n,gfp) (failed ? NULL : calloc(1,n))
#define kvfree free
#define amdgpu_device_flush_hdp(a,b) (++flushed)
static int gfx10_copy_local_fw(struct amdgpu_device *a,struct amdgpu_bo *b,u64 addr,unsigned off,const void *src,unsigned n,const char *name){
 assert(n==len+(a->cyan?512:0));
 assert(memcmp(src,image,len)==0);
 for(unsigned i=len;i<n;i++)assert(!((unsigned char *)src)[i]);
 copied++;
 return b->unused;
}
""" +helper+r"""
int main(void){
 struct amdgpu_device a={1};
 struct amdgpu_bo b={0};
 memset(image,0x7d,sizeof image);
 for(unsigned i=0;i<2;i++){
  len=i?0x40180:0x40200;
  copied=flushed=0;
  assert(gfx10_stage188(&a,&b,0,1,image,len,"test")==-EINVAL);
  assert(gfx10_stage188(&a,&b,0,0,image,len-1,"test")==-EINVAL);
  failed=1;
  assert(gfx10_stage188(&a,&b,0,0,image,len,"test")==-ENOMEM);
  failed=0;
  assert(!copied && !flushed);
  b.unused=-EIO;
  assert(gfx10_stage188(&a,&b,0,0,image,len,"test")==-EIO);
  assert(copied==1 && !flushed);
  b.unused=0;
  assert(!gfx10_stage188(&a,&b,0,0,image,len,"test"));
  assert(copied==2 && flushed==1);
  a.cyan=0;
  assert(!gfx10_stage188(&a,&b,0,0,image,len,"test"));
  assert(copied==3 && flushed==1);
  a.cyan=1;
 }
}
"""
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-Wall','-Werror','-O2','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Both sizes passed copy, padding, bounds, allocation, readback failure, flush and legacy path checks')
