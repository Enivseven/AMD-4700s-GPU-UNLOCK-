from pathlib import Path
import tempfile,subprocess,csv
s=Path('gfx_v10_0.c').read_text()
rows=list(csv.DictReader(Path(__file__).with_name('round31-transfer.csv').open()))
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
#include "../include/asic_reg/gc/gc_10_1_0_offset.h"
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
struct amdgpu_device {struct {struct {int max_texture_channel_caches;} config;} gfx;u32 rmmio_size;};
static u32 regs[16][16],idx,locked,nwrites,drop;
static int prime_map_observe=1,prime_gus_observe=1,prime_pfp_pages,prime_gl2_mode=1,prime_tcc_trial;
#define gfx10_4700s_tcc_profile(a) 1
#define mutex_lock(m) locked++
#define mutex_unlock(m) locked--
#define gfx_v10_0_select_se_sh(a,b,c,d,e) idx=(d)
#define WREG32(r,v) wr(r,v)
#define RREG32(r) rd(r)
#define RREG32_SOC15(g,i,r) state[r]
#define dev_info(a,b,c,d,e,f,g,h) assert(d==nwrites)
static u32 state[65536],src[16];
static const u32 table[][4]={
'''+''.join('{%d,%d,%s,%s},\n'%(int(x['UMC_byte'],16)//4,int(x['GC_byte'],16)//4,x['live_UMC'],x['live_GC']) for x in rows)+r'''
};
static u32 rd(u32 r){
 assert(locked==1 && idx<16);
 for(int j=0;j<16;j++){
  if(table[j][0]==r)return src[j];
  if(table[j][1]==r)return regs[idx][j];
 }
 assert(0);
}
static void wr(u32 r,u32 val){
 assert(locked==1 && idx<16);
 for(int j=0;j<16;j++)if(table[j][1]==r){
  assert(val==src[j] && regs[idx][j]!=val);
  assert(j ? nwrites<160 : nwrites>=160);
  if(++nwrites!=drop)regs[idx][j]=val;
  return;
 }
 assert(0);
}
'''
c+=s[s.index('static int gfx10_decoder_trial('):s.index('static int gfx_v10_0_cp_gfx_load_pfp_microcode(')]
c+="""
int main(void){
 struct amdgpu_device a={.gfx.config.max_texture_channel_caches=16,.rmmio_size=0x80000};
 state[mmGRBM_STATUS2]=0x118008;state[mmGRBM_STATUS3]=0x10000000;
 state[mmGCEA_ADDRNORM_BASE_ADDR0]=31;state[mmGCEA_ADDRNORM_LIMIT_ADDR0]=0x47000;
 state[mmGCEA_ADDRNORMDRAM_HOLE_CNTL]=0x8001;state[mmGCEA_ERR_STATUS]=0x300;
 state[mmGCEA_SDP_CREDITS]=0x101bf;
 for(drop=0;drop<=448;drop++){
 nwrites=idx=0;
 for(unsigned j=0;j<16;j++){src[j]=table[j][2];for(int k=0;k<16;k++)regs[k][j]=table[j][3];}
 if(drop>176 && drop<=192)src[drop-177]^=1;
 if(drop>192)regs[(drop-193)/16][(drop-193)%16]^=1;
 int r=gfx10_decoder_trial(&a);
 assert(r==(drop==0?0:drop<=176?-EIO:-EBUSY));
 assert(nwrites==(drop==0?176:drop<=176?drop:0));assert(!locked&&idx==U32_MAX);
 }
}
"""
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('449 cases: success, 176 dropped writes, 16 source and 256 initial destination mismatches.')
