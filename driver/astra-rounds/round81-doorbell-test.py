from pathlib import Path
import tempfile,subprocess
b=Path(__file__).parent
src=(Path((b/'round81-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
a=src.index('	if (prime_rb_mode && prime_ring_trial')
z=src.index('	r = gfx_v10_0_cp_gfx_enable(adev, true);',a)
fn=src[a:z]
c=r'''
#include <stdint.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define CP_RB_DOORBELL_CONTROL__DOORBELL_EN_MASK 0x40000000u
#define REG_GET_FIELD(v,a,b) (((v)&0xffffffc)>>2)
#define gfx10_ring80_status(...)
#define gfx10_atom_trace_enabled(a) 1
#define gfx10_4700s_tcc_profile(a) 1
#define atom75_enabled() 1
#define RREG32_SOC15(a,b,c) control
struct device {struct {struct {unsigned doorbell_index;} gfx_ring[1];} gfx;};
int prime_rb_mode,prime_ring_trial=1;
u32 control;
int check(struct device *adev){
'''+fn+r'''
return 0;}
int main(void){
struct device d={0};d.gfx.gfx_ring[0].doorbell_index=13;
prime_rb_mode=1;control=0;assert(check(&d)==-EIO);
control=0x40000000|48;assert(check(&d)==-EIO);
control=0x40000000|52;assert(check(&d)==0);
prime_rb_mode=2;assert(check(&d)==-EIO);control=52;assert(check(&d)==0);
control=U32_MAX;assert(check(&d)==-EIO);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['gcc','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('PASS legacy enabled, wrong index, missing enable, direct WPTR, invalid read')
