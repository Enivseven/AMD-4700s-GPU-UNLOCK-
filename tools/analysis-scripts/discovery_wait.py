"""Compile archived discovery routines in userspace against a mock bus. No hardware."""
from pathlib import Path
import subprocess,tempfile
stub=r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
#define U32_MAX UINT32_MAX
#define BINARY_SIGNATURE 0x28211407
#define DISCOVERY_TMR_SIZE 10240
#define DISCOVERY_TMR_OFFSET 65536
#define AMD_SRIOV_MSG_IPD_TABLE_ID 0
#define le32_to_cpu(x) (x)
#define dev_err(...) ((void)0)
#define amdgpu_sriov_vf(a) false
#define amdgpu_sriov_xgmi_connected_to_cpu(a) false
#define amdgpu_virt_get_dynamic_data_info(...) (-EINVAL)
#define amdgpu_acpi_get_tmr_info(...) (-EINVAL)
#define amdgpu_discovery_read_binary_from_sysmem(...) (-EINVAL)
static u32 buf[2560],input[2560],marker,ctrl;
#define kzalloc(n,g) buf
struct binary_header {u32 binary_signature;};
struct amdgpu_device {
 struct {int is_dynamic_crit_regn_enabled;struct {u64 offset,size_kb;}crit_regn_tbl[1];}virt;
 struct {u64 offset,size;bool reserve_tmr;void *bin;struct {void *data;u64 size;}debugfs_blob;}discovery;
};
static int sleeps,reads,delay,fetches;
#define msleep(n) (sleeps+=(n))
#define mmMP0_SMN_C2PMSG_33 (reads++<delay?0:marker)
#define mmRCC_CONFIG_MEMSIZE 256
#define mmDRIVER_SCRATCH_2 (ctrl?10240:0)
#define mmDRIVER_SCRATCH_0 0x123400
#define mmDRIVER_SCRATCH_1 0
#define RREG32(x) (x)
static void amdgpu_device_vram_access(struct amdgpu_device *a,u64 pos,u32 *out,u64 n,bool wr){
 assert(!wr && (n==4||n==10240));
 assert(pos==((NEW && ctrl==1 && fetches)?0x123400:0xfff0000));
 fetches++;
 if(pos==0x123400 || ctrl==2) memcpy(out,input,n);
 else memset(out,255,n);
}
'''
main=r'''
int main(void){
 assert(fread(input,1,1104,stdin)==1104 && input[0]==BINARY_SIGNATURE);
 for(ctrl=0;ctrl<=2;ctrl++)for(int k=0;k<4;k++){
 struct amdgpu_device a={0};a.discovery.size=10240;
 marker=k==0?UINT32_MAX:0x80000000;
 delay=k<2?0:k==2?100:2000;
 sleeps=reads=fetches=0;
 bool sys=false;
 #if NEW
 assert(amdgpu_discovery_get_tmr_info(&a,&sys)==0 && !sys);
 assert(amdgpu_discovery_read_binary_from_mem(&a,(uint8_t*)buf,sys)==0);
 #else
 assert(amdgpu_discovery_read_binary_from_mem(&a,(uint8_t*)buf)==0);
 #endif
 bool ok=amdgpu_discovery_verify_binary_signature((uint8_t*)buf);
 assert(sleeps==delay && reads==(delay<2000?delay+1:2000));
 assert(fetches==1+NEW);
 assert(ok==(ctrl==2 || (NEW && ctrl==1)));
 printf("new=%d data=%u poll=%d sleeps=%d vram_reads=%d signature_ok=%d\n",NEW,ctrl,reads,sleeps,fetches,ok);
 }}
'''
with tempfile.TemporaryDirectory() as tmp:
 for i,folder in enumerate(['linux-6.19.10','linux-v7.3.6/drivers/gpu/drm/amd/amdgpu']):
  src=Path('sources',folder,'amdgpu_discovery.c').read_text()
  def extract(name):
   pos=src.index(' '+name+'(')
   return src[src.rindex('\nstatic ',0,pos):src.index('\n}',pos)+2]
  c=stub+(extract('amdgpu_discovery_get_tmr_info') if i else '')+extract('amdgpu_discovery_read_binary_from_mem')+extract('amdgpu_discovery_verify_binary_signature')+main
  exe=tmp+'/test'
  subprocess.run(['cc','-DNEW='+str(i),'-x','c','-','-o',exe],input=c.encode(),check=True)
  subprocess.run([exe],input=Path('logs/ssd-evidence/bc250-reference-ipd.bin').read_bytes(),check=True)
