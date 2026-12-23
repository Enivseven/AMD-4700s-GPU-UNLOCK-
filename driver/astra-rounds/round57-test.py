"""Compile the actual patched wait loop with synthetic reads, no hardware."""
from pathlib import Path
import tempfile,subprocess
root=Path(__file__).parent
src=(Path((root/'round57-build-dir.txt').read_text().strip())/'amd/amdgpu/amdgpu_discovery.c').read_text()
a=src.index('for (i = 0; i < 2000; i++)',src.index('static int amdgpu_discovery_read_binary_from_mem'))
b=src.index('if (trace)\n\t\t\tdev_info',a)
code='''
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
#define U32_MAX UINT32_MAX
#define BIT(n) (1U<<(n))
#define RREG32(x) samples[reads++]
#define msleep(n) (sleeps+=(n))
static uint32_t samples[2000];
static void check(bool trace,int expected,uint32_t unavailable_expected,bool ready){
 int reads=0,sleeps=0,i;
 uint32_t msg,first=0,unavailable=0;
'''+src[a:b]+'''
 assert(reads==expected && sleeps==expected-(int)ready);
 assert((i<2000)==ready && unavailable==unavailable_expected);
 assert(first==(trace?samples[0]:0));
 assert(msg==samples[expected-1]);
}
int main(void){
 for(int i=0;i<2000;++i) samples[i]=UINT32_MAX;
 check(false,1,0,true);
 check(true,2000,2000,false);
 samples[1999]=0x80000000;
 check(true,2000,1999,true);
 samples[1]=0;
 samples[2]=0x80000001;
 check(true,3,1,true);
 samples[0]=0x80000000;
 check(true,1,0,true);
 for(int i=0;i<2000;++i) samples[i]=0;
 check(true,2000,0,false);
 check(false,2000,0,false);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'test'
    subprocess.run(['gcc','-Wall','-Wextra','-Werror','-std=c11','-x','c','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('PASS 7 synthetic cases against patched polling loop')
