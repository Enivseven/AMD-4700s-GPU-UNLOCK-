from pathlib import Path
import tempfile,subprocess,re,struct
b=Path(__file__).parent
src=(Path((b/'round77-build-dir.txt').read_text().strip())/'amd/amdgpu/gfx_v10_0.c').read_text()
fn=src[src.index('static int atom74_write'):src.index('static void gfx10_atom_trace_state(')]
rom=next((Path.home()/'ai-projects/amd-4700s-research/extracted/atom').glob('bc250-3-00-bin*.rom')).read_bytes()
pairs=[struct.unpack_from('<II',rom,0xaae9+8*i) for i in range(16)]
assert pairs==[(int(x,16),int(y,16)) for x,y in re.findall(r'{(0x14\w+),(0x2a\w+)}',fn)]
print('ROM 0xaae9 all 16 source / destination pairs match')
s=(b/'round75-source.txt').read_text().splitlines()[5:]
assert len(set(x.split(' ',2)[2] for x in s[1:]))==1
init=''.join('reg[%s]=%s;'%tuple(t.split('=')) for t in s[1].split()[2:])
c=r'''
#include <stdint.h>
#include <stdbool.h>
bool amdgpu_13fd_atom_memory=true;
#include <stdio.h>
#include <assert.h>
#include <errno.h>
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*x))
#define PP_GFXOFF_MASK 0x8000
struct amdgpu_device {u32 rmmio_size; struct {u32 gart_start,gart_end;} gmc;};
int amdgpu_runtime_pm,amdgpu_pp_feature_mask;
u32 reg[0x20000],views[16][128],view=U32_MAX,held,n,drop,last;
u32 *pick(u32 x){assert(x<0x20000);return x>=0x2a30 && x<0x2a80 && view<16 ? &views[view][x-0x2a00] : &reg[x];}
#define RREG32(x) (*pick(x))
#define WREG32(x,y) do{last=x;if(++n!=drop) *pick(x)=y;}while(0)
#define dev_info(...)
#define module_param_named(...)
#define MODULE_PARM_DESC(...)
#define dev_err(...)
#define atom74_sample(...)
#define udelay(x)
#define mutex_lock(x) assert(!held++)
#define mutex_unlock(x) assert(held--==1)
#define gfx_v10_0_select_se_sh(a,b,c,d,e) view=d
void reset(void){n=last=0;
'''+init+r'''
reg[0x277b]=1;reg[0x2afa]=0x3f3f3f4f;reg[0xcc34]=0x100ff;reg[0x2985]=0x11800;reg[0x2986]=0x11bff;reg[0x2980]=0x460;reg[0x2981]=0x46f;reg[0xcc4a]=0;}
'''+fn+r'''
int main(void){
struct amdgpu_device a={524288,{0,0x1fffffff}};
prime_tcc_window=true;reset();reg[0x1400c]=U32_MAX;assert(atom74_program(&a)<0 && !n);
reset();reg[0x1a857]=0;assert(atom74_program(&a)<0 && !n);
reset();assert(!atom74_program(&a));assert(last==0xcc4a && !held && view==U32_MAX);
assert(n==8+15+5+16*21+20+6);
for(int i=0;i<16;i++)assert(views[i][0x67]==1 && views[i][0x79]==0xfdc76543);
for(int i=0;i<8;i++)assert(reg[0x2964+i]==reg[0x1a850+i]);
for(int i=0;i<16;i++){assert(views[i][0x34]==31 && views[i][0x35]==0x47000 && views[i][0x43]==0x8001 && views[i][0x47]==0x23cf);}
assert(reg[0x1a147]==0x23cf && reg[0x1a134]==31 && reg[0x1a143]==0x8001 && reg[0x1a135]==0x47000 && reg[0x1a179]==0xfdc76543);
reset();drop=365;assert(atom74_program(&a)==-EIO && !reg[0xcc4a]);
reset();drop=384;assert(atom74_program(&a)==-EIO && !reg[0xcc4a]);
reset();views[3][0x47]=0;drop=29+3*21;assert(atom74_program(&a)==-EIO && !held && view==U32_MAX && !reg[0xcc4a]);
reset();drop=390;assert(atom74_program(&a)==-EIO && !reg[0xcc4a]);
puts("PASS guards, live NB, 16 views, enable last, dropped bank / enable, unlock");}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['gcc','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
