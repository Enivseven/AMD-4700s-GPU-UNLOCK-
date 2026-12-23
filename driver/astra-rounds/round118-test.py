from pathlib import Path
import ast,re,subprocess,tempfile
b=Path(__file__).resolve().parent
amd=Path((b/'round118-build-dir.txt').read_text().strip())/'amd'
src=(amd/'amdgpu/gfx_v10_0.c').read_text()
fn=(b/'round118-shader.c').read_text()
assert fn in src
code=ast.literal_eval((b/'round113-asm.txt').read_text().splitlines()[0])
assert [int(i,16) for i in code[:18]]==[int(i,16) for i in re.findall('0x[0-9a-f]+',fn.split('static const u32 code[] = {')[1].split('};')[0])]
fn=fn[fn.index('static u32 gfx10_array110('):]
inc=amd/'include/asic_reg/gc'
c=r'''
#include <stdint.h>
#define prime_shader_se 3
static unsigned prime_shader_sa=1;
#include <stdio.h>
static void mocklog(void *dev,const char *fmt,...){}
#include <stdbool.h>
#include <errno.h>
#include <assert.h>
#include "gc_10_1_0_offset.h"
#include "gc_10_1_0_sh_mask.h"
typedef uint32_t u32;
typedef uint64_t u64;
struct amdgpu_vmid_mgr {struct {struct dma_fence *pasid_mapping;} ids[1];};
struct amdgpu_device {void *dev;u64 fence_context;struct {struct amdgpu_vmid_mgr id_mgr[1];}vm_manager;struct {u64 gart_start,gart_end;} gmc;struct {u32 wb[1];}wb;unsigned usec_timeout;};
struct amdgpu_ib {u64 gpu_addr;u32 *ptr,length_dw;};
struct ops {int emit_ib;};
struct amdgpu_ring {struct amdgpu_device *adev;struct ops *funcs;struct {int ready;}sched;struct {u32 sync_seq,last_seq;}fence_drv;int idx,vm_hub;};
#define PACKET3_NOP 0x10
#define PACKET3(op,n) (0xc0000000U|((n)<<16)|((op)<<8))
#define amdgpu_ring_emit_ib(q,j,b,f) do{assert((b)->length_dw==256);assert((b)->ptr==ram+533504+issued*1024);assert((b)->gpu_addr==0x400000+4*(533504+issued*1024));assert((b)->ptr[35]==0xc0db1000);for(int x=36;x<256;x++)assert(!(b)->ptr[x]);for(int x=0;x<35;x++)pkts[count++]=(b)->ptr[x];}while(0)
static u32 ram[537600],pkts[48],count,mode,issued,allocs,mid,hdp,tlb;
#define BIT(x) (1U<<(x))
#define REG_GET_FIELD(v,r,f) (((v)&r##__##f##_MASK)>>r##__##f##__SHIFT)
#define PAGE_SIZE 4096
#define U32_MAX UINT32_MAX
#define ARRAY_SIZE(x) (sizeof(x)/sizeof(*x))
#define amdgpu_bo_create_kernel(a,b,c,d,e,g,p) ((void)(a),assert((b)==sizeof(ram)),++allocs,*(p)=ram,*(g)=0x400000,0)
#define IS_ALIGNED(x,y) (!((x)%(y)))
#define dma_wmb() ((void)0)
#define dma_rmb() ((void)0)
#define amdgpu_device_flush_hdp(a,b) (++hdp)
#define amdgpu_gmc_flush_gpu_tlb(a,b,c,d) (++tlb)
static unsigned locks,views,restores;
#define mutex_lock(p) assert(locks++==0)
#define mutex_unlock(p) assert(--locks==0)
#define gfx_v10_0_select_se_sh(a,se,sa,ins,x) do{assert(locks==1 && 2*(se)+(sa)==views%4);views++;}while(0)
#define WREG32_SOC15(g,b,r,v) do{assert(locks==1 && (r)==mmGRBM_GFX_INDEX && (v)==0xe0000000);restores++;}while(0)
#define RREG32_SOC15(g,b,r) ((r)==mmCP_ME_CNTL?0x15000000:(r)==mmGRBM_GFX_INDEX?0xe0000000:0)
#define dev_info(...) do{if(0)mocklog(__VA_ARGS__);}while(0)
#define amdgpu_ring_alloc(q,n) (count=0,(n)==8&&mode==10?-ENOMEM:0)
#define amdgpu_ring_write(q,x) pkts[count++]=(x)
#define PACKET3_COMPUTE(op,n) (0xc0000002u|((op)<<8)|((n)<<16))
#define PACKET3_SET_SH_REG 0x76
#define PACKET3_SET_SH_REG_START 0x2c00
#define PACKET3_DISPATCH_DIRECT 0x15
#define SOC15_REG_OFFSET(g,b,r) (0x1260+(r)+0*r##_BASE_IDX)
#define lower_32_bits(v) ((u32)(v))
#define upper_32_bits(v) ((u32)((v)>>32))
#define amdgpu_ring_emit_fence(q,a,c,f) do{assert((c)==0xb0f0cafeu&&issued==2&&!mid++);if(mode!=9)adev->wb.wb[0]=(c);}while(0)
struct dma_fence {int refs;u64 context,seqno;};
static struct dma_fence stub,vm;
#define atomic_read(x) (*(x))
#define dma_fence_wait_timeout(d,i,t) ((mode==1||(mode==7&&issued==2))?0:1)
#define dma_fence_get_status(d) (mode==17||mode==18||(mode==23&&(d)==&vm)?-EIO:1)
#define dma_fence_put(d) assert((d)->refs--==1)
struct drm_sched_entity {struct amdgpu_ring *ring;};
struct amdgpu_job {int num_ibs;struct amdgpu_ib ibs[1];};
static struct amdgpu_job item;
#define amdgpu_job_alloc(a,v,e,o,n,j,id) ((*(j)=&item),0)
#define amdgpu_job_submit(j) (assert((j)->num_ibs==1),mock_schedule(entity->ring,&(j)->ibs[0]))
#define amdgpu_ring_commit(q) do{if(!count)break;u32 *o=ram+(pkts[24]-0x400000)/4,*v=o+66560;for(int j=0;j<(int)pkts[31]*32;j++){o[2*j]=v[2*j]+v[2*j+1];o[2*j+1]=((mode==13?2:j/32%2)<<18)|((j/64%2)<<9)|((mode==8)<<16)|((mode==5)<<10);}if(mode==6)o[31]=0xcafedead;if(mode==2)o[0]^=1;if(mode==3)o[1024]=0;if(mode==14&&issued==4)o[65536]=0;if(mode==12)o[133120]=0;if(mode==15)v[0]^=1;if(mode==16)v[1024]=0;}while(0)
static struct dma_fence *mock_schedule(struct amdgpu_ring *q,struct amdgpu_ib *b){
 count=0;amdgpu_ring_emit_ib(q,0,b,0);assert(pkts[31]==(16u<<(2*issued)));
 assert(pkts[24]==0x401000+issued*0x82000);issued++;
 if(mode==18){assert(!stub.refs++);return &stub;}
 assert(!stub.refs++);q->fence_drv.sync_seq++;
 if(mode!=19)q->fence_drv.last_seq++;
 if((mode==0||mode>=20)&&issued==1){
 vm.context=mode==21;vm.seqno=mode==22?1:2;
 q->adev->vm_manager.id_mgr[0].ids[0].pasid_mapping=mode==20?NULL:&vm;
 q->fence_drv.sync_seq++;q->fence_drv.last_seq++;
 }
 amdgpu_ring_commit(q);return &stub;}
#define udelay(x) ((void)0)
#define READ_ONCE(v) (v)
#define WRITE_ONCE(v,x) ((v)=(x))
#define le32_to_cpu(x) (x)
#define cpu_to_le32(x) (x)
#define gfx10_kcq93_state(q,p,m) (mode==4||(mode==11&&mid)?-EIO:0)
'''+fn+r'''
int main(void){
 prime_shader_sa=1;assert(gfx10_array110(0)==1);prime_shader_sa=3;assert(gfx10_array110(1)==0x10001);prime_shader_sa=1;
 struct amdgpu_device a={.usec_timeout=4,.gmc.gart_end=0x1fffffff};
 struct ops ops={1};struct amdgpu_ring q={&a,&ops};struct gfx10_shader94 s={};
 for(mode=0;mode<24;mode++){
 locks=views=restores=hdp=tlb=mid=count=issued=allocs=0;
 q.sched.ready=1;q.fence_drv.last_seq=q.fence_drv.sync_seq=1;
 int r=gfx10_shader94_run(&q,&s,0,0x500000,&(struct drm_sched_entity){&q});
 assert(!stub.refs);
 assert(hdp==1+issued && tlb==1 && !locks && views==4*restores);if(!mode)assert(restores==5);
 if(mode==14){assert(r==-EIO&&issued==4);continue;}
 if(mode>=12){assert(r==-EIO && issued==1);continue;}
 if(mode>=9){
 assert(r==(mode==9?-ETIMEDOUT:mode==10?-ENOMEM:-EIO));
 assert(issued==2 && mid==(mode!=10));continue;
 }
 assert(mid==(mode==0));
 assert(r==(mode==0?0:(mode==1||mode==7)?-ETIMEDOUT:-EIO));
 assert(allocs==1 && issued==(mode==0?4:mode==7?2:1));
 assert(count==35 && count+8<=48);
 assert(pkts[1]==0x204 && pkts[5]==32 && pkts[9]==0x20c && pkts[10]==0x4000);
 assert(pkts[23]==0x240 && pkts[24]==0x401000+(issued-1)*0x82000 && pkts[25]==0);
 assert(pkts[26]==0xc0027602 && pkts[27]==0x216 && pkts[28]==1 && pkts[29]==1);
 assert(mmCOMPUTE_STATIC_THREAD_MGMT_SE1==mmCOMPUTE_STATIC_THREAD_MGMT_SE0+1);
 assert(pkts[30]==0xc0031502 && pkts[31]==(16u<<(2*(issued-1))) && pkts[34]==0x8005 && pkts[15]==0x84);
 }
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/test'
 subprocess.run(['cc','-I',str(inc),'-Wall','-Werror','-x','c','-','-o',exe],input=c,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS verified VM mapping fence, absent/wrong ring/stale/error mapping rejection, mock scheduled job submission errors, DMA fence status and refcount, sequence mismatch, vector addition, wrong sum, changed input, input guard, four disjoint regions, one TLB preparation, IB addresses, padding, HDP per IB, rejection of premature writes, LLVM shader bytes, both SE mask packet fields, packet length and addresses, dispatch dimensions, mock success, missing fence, bad lane, out-of-bounds output, queue error, both engines, 16/64/256/1024 groups, accepted SIMD0 and SIMD2, rejected SE2, rejected SA1 and out-of-mask WGP, missing lane, four serial fences, stale second fence and midpoint timeout/allocation/queue errors stop submission')
