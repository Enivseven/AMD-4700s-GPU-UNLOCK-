from pathlib import Path
import tempfile,subprocess
s=Path('gfx_v10_0.c').read_text()
c=r'''
#include <stdint.h>
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include <string.h>
#include "../include/asic_reg/gc/gc_10_1_0_offset.h"
typedef uint32_t u32;
#define U32_MAX UINT32_MAX
struct amdgpu_device {struct {struct {int max_texture_channel_caches;} config;} gfx;};
static u32 regs[16][8192],idx,locked,writes,drop;
static int prime_map_observe=1;
#define gfx10_4700s_tcc_profile(a) 1
#define mutex_lock(m) locked++
#define mutex_unlock(m) locked--
#define gfx_v10_0_select_se_sh(a,b,c,d,e) idx=(d)
#define WREG32_SOC15(g,i,r,v) wr(r,v)
#define RREG32_SOC15(g,i,r) regs[idx][r]
#define dev_err(...)
#define dev_info(a,b,c,d) assert(d==(writes-(drop && drop<=45))/3)
static void wr(u32 r,u32 val){
 assert(locked==1 && idx==1+writes/3 && idx<16);
 if(writes%3==0)assert(r==mmGCEA_ADDRNORM_LIMIT_ADDR0 && val==0x47000);
 if(writes%3==1)assert(r==mmGCEA_ADDRNORMDRAM_HOLE_CNTL && val==0x8001);
 if(writes%3==2)assert(r==mmGCEA_ADDRNORM_BASE_ADDR0 && val==31);
 if(drop!=++writes)regs[idx][r]=val;
}
'''
c+=s[s.index('static bool gfx10_map_matches('):s.index('static int gfx_v10_0_cp_gfx_load_pfp_microcode(')]
c+="""
int main(void){
 struct amdgpu_device a={.gfx.config.max_texture_channel_caches=16};
 for(drop=0;drop<=61;drop++){
 memset(regs,0,sizeof(regs));writes=idx=0;
 for(int k=0;k<16;k++){
 regs[k][mmGCEA_SDP_CREDITS]=0x101bf;regs[k][mmGCEA_ERR_STATUS]=0x300;
 }
 regs[0][mmGRBM_STATUS2]=0x118008;regs[0][mmGRBM_STATUS3]=0x10000000;
 regs[0][mmGCEA_ADDRNORM_BASE_ADDR0]=31;regs[0][mmGCEA_ADDRNORM_LIMIT_ADDR0]=0x47000;
 regs[0][mmGCEA_ADDRNORMDRAM_HOLE_CNTL]=0x8001;
 if(drop>=46)regs[drop-46][mmGCEA_ERR_STATUS]=0x700;
 int r=gfx10_map_fill(&a);
 assert(r==(drop==0?0:drop<=45?-EIO:-EBUSY));
 assert(writes==(drop==0?45:drop<=45?drop:0));assert(!locked&&idx==U32_MAX);
 }
}
"""
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('62 cases passed: success, 45 dropped writes, 16 mismatched views. No writes to view 0.')
