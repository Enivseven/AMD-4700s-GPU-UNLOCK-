from pathlib import Path
import subprocess,tempfile
s=Path('gfx_v10_0.c').read_text()
c=Path.home().joinpath('4700s-astra-brief/round18-test.py').read_text().split("c=r'''")[1].split('static int prime_gus_observe')[0].replace(' kiq[1];',' kiq[1];struct {uint64_t pfp_fw_gpu_addr;} pfp;')
c+="""
#define gfx10_local_fw(a,b) 1
#define mutex_lock(m) locked++
#define mutex_unlock(m) locked--
#define gfx_v10_0_select_se_sh(a,b,c,d,e) idx=(d)
#define WREG32_SOC15(g,i,r,v) wr(r,v)
static u32 regs[65536],idx,locked,writes,drop;
static int prime_tcc_trial,prime_gl2_mode=1,prime_vm_mode=1;
static void wr(u32 r,u32 val){
 assert(locked==1 && idx==0);
 writes++;
 if(writes==1)assert(r==mmGCEA_ADDRNORM_LIMIT_ADDR0 && val==0x47000);
 else if(writes==2)assert(r==mmGCEA_ADDRNORMDRAM_HOLE_CNTL && val==0x8001);
 else assert(writes==3 && r==mmGCEA_ADDRNORM_BASE_ADDR0 && val==31);
 if(drop!=writes)regs[r]=val;
}
"""
c+=s[s.index('static int gfx10_norm_trial('):s.index('static int gfx_v10_0_cp_gfx_load_pfp_microcode(')]
c+="""
int main(void){
 struct amdgpu_device a={.gfx.pfp.pfp_fw_gpu_addr=0x46fd80000ULL,.gmc={0x460000000ULL,0x46fffffffULL}};
 for(drop=0;drop<=5;drop++){
 memset(regs,0,sizeof(regs));writes=0;
 regs[mmGCEA_SDP_CREDITS]=0x101bf;regs[mmGCEA_ERR_STATUS]=0x300;
 regs[mmGUS_SDP_ENABLE]=1;regs[mmGUS_SDP_CREDITS]=0x3f3fff;
 regs[mmGRBM_STATUS2]=0x118008;regs[mmGRBM_STATUS3]=0x10000000;
 regs[mmCP_ME_CNTL]=0x15000000;regs[mmGB_ADDR_CONFIG]=0x44;
 if(drop==4)regs[mmGCEA_ADDRNORM_BASE_ADDR0]=1;
 if(drop==5)regs[mmCP_STAT]=~0u;
 int r=gfx10_norm_trial(&a);
 assert(r==(drop==0?0:drop<4?-EIO:-EBUSY));
 assert(writes==(drop==0?3:drop<4?drop:0));assert(!locked&&idx==U32_MAX);
 }
}
"""
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'mock'
 subprocess.run(['gcc','-I.','-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
print('Ordering, dropped writes, busy and nonempty guards, lock and index restore passed')
