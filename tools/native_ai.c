/* Standard AMDGPU render-node compute queue smoke test. Two learned matrix layers with ReLU. */
#include <drm/amdgpu_drm.h>
#include <time.h>
#include <glob.h>
#include <math.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define CHECK(expr) do { if ((expr) < 0) { perror(#expr); exit(1); } } while (0)
static void query(int fd, uint32_t id, void *out, uint32_t size)
{
    struct drm_amdgpu_info info = {
        .return_pointer = (uintptr_t)out, .return_size = size, .query = id
    };
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_INFO, &info));
}
static uint32_t *map(int fd, uint32_t handle, size_t size)
{
    union drm_amdgpu_gem_mmap req = { .in.handle = handle };
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_MMAP, &req));
    void *p = mmap(NULL, size, PROT_READ|PROT_WRITE, MAP_SHARED, fd, req.out.addr_ptr);
    if (p == MAP_FAILED) { perror("mmap"); exit(1); }
    return p;
}
/* gfx1010 matrix149 and cyan_emit143 max(x,y), identical to the kernel tests. */
static const uint32_t mat[] = {0xb903f817,0x87028f02,0x8f028502,0x4a020002,0x360202ff,0x000001ff,0x34040283,0x360604ff,0x00000f80,0x360c04ff,0x00000878,0x4a0606ff,0x00041000,0x4a0c0cff,0x00041004,0x7e080280,0xbe820390,0xdc308000,0x05000003,0xdc308000,0x07000006,0xbf8c3f70,0x100a0f05,0x06080b04,0x4a060688,0x4a0c0cff,0x00000080,0x80828102,0xbf078002,0xbf85fff3,0x7e0a0203,0xdc748000,0x00000402,0xbf810000};
static const uint32_t relu[] = {0xb903f817,0x8702ff02,0x000003ff,0x8f028502,0x4a020002,0x360202ff,0x00007fff,0x34040283,0x4a0604ff,0x00041000,0xdc348000,0x04000003,0xbf8c3f70,0x7e0c0304,0x20080b04,0x7e0a0203,0xdc748000,0x00000402,0xbf810000};
static int prime_fd(void)
{
    const char *p=getenv("DRI_PRIME"), *alias=getenv("prime");
    if ((!p && !alias) || (p && strcmp(p,"1")) || (alias && strcmp(alias,"1")))
        return -1;
    glob_t g={0};
    if (glob("/sys/class/drm/renderD*/device/boot_vga",0,NULL,&g)) return -1;
    int count=0;
    char path[64]={0};
    for(size_t i=0;i<g.gl_pathc;i++) {
        FILE *f=fopen(g.gl_pathv[i],"r");
        if(!f) return -1;
        int ch=fgetc(f);
        fclose(f);
        unsigned n;
        if(ch=='0' && sscanf(g.gl_pathv[i],"/sys/class/drm/renderD%u/",&n)==1) {
            snprintf(path,sizeof(path),"/dev/dri/renderD%u",n);
            count++;
        }
    }
    globfree(&g);
    if(count!=1) return -1;
    printf("PRIME selected %s\n",path);
    return open(path,O_RDWR|O_CLOEXEC);
}

static float weights[2][256], x[512], expected[512];
static int goal[32];
static void inputs(void)
{
    if(fread(weights,sizeof(weights),1,stdin)!=1 || fgetc(stdin)!=EOF) exit(10);
    for(unsigned i=0;i<512;i++)
        if(!isfinite(weights[i/256][i%256]) || fabsf(weights[i/256][i%256])>32) exit(11);
    unsigned row=0;
    for(int mask=0;mask<32 && row<32;mask++) {
        if(__builtin_popcount(mask)!=3) continue;
        for(int lane=0;lane<5 && row<32;lane++,row++){
            float *v=x+16*row;
            v[lane]=v[10]=1;
            int best=10;
            for(int j=0;j<5;j++){
                if(mask&(1<<j)) v[j+5]=1;
                else if(abs(j-lane)<abs(best-lane)) best=j;
            }
            goal[row]=1+(best>lane)-(best<lane);
        }
    }
}
int main(void)
{
    setbuf(stdout,NULL);
    inputs();
    int fd=prime_fd();
    CHECK(fd);
    char name[64] = {0};
    struct drm_version ver = { .name_len = sizeof(name)-1, .name = name };
    CHECK(ioctl(fd, DRM_IOCTL_VERSION, &ver));
    if (strcmp(name,"amdgpu")) return 3;
    struct drm_amdgpu_info_device info = {0};
    uint32_t accel = 0;
    query(fd, AMDGPU_INFO_ACCEL_WORKING, &accel, sizeof(accel));
    query(fd, AMDGPU_INFO_DEV_INFO, &info, sizeof(info));
    if (info.device_id != 0x13fd || info.virtual_address_alignment != 4096)
        return 4;
    printf("%s %d.%d id=%x family=%u accel=%u va_alignment=%u\n",
           name,ver.version_major,ver.version_minor,info.device_id,
           info.family,accel,info.virtual_address_alignment);
    if (!accel) { puts("No acceleration advertised. Skipping submission."); return 5; }
    for (unsigned i=0; i<2; i++) {
        struct drm_amdgpu_info_hw_ip ip={0};
        struct drm_amdgpu_info req={
            .return_pointer=(uintptr_t)&ip, .return_size=sizeof(ip),
            .query=AMDGPU_INFO_HW_IP_INFO,
            .query_hw_ip.type=i ? AMDGPU_HW_IP_COMPUTE : AMDGPU_HW_IP_GFX
        };
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_INFO, &req));
        printf("%s rings=%#x\n",i?"compute":"gfx",ip.available_rings);
        if (ip.available_rings!=i) return 6;
    }
    const unsigned size[2]={4096,0x42000};
    union drm_amdgpu_ctx ctx={.in.op=AMDGPU_CTX_OP_ALLOC_CTX};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_CTX, &ctx));
    uint32_t id=ctx.out.alloc.ctx_id;
    struct drm_amdgpu_bo_list_entry entries[2]={0};
    struct drm_amdgpu_gem_va va[2]={0};
    uint32_t *cpu[2];
    for (unsigned i=0; i<2; i++) {
        union drm_amdgpu_gem_create bo={
            .in={.bo_size=size[i],.alignment=4096,.domains=AMDGPU_GEM_DOMAIN_GTT}
        };
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_CREATE, &bo));
        entries[i].bo_handle=bo.out.handle;
        cpu[i]=map(fd,bo.out.handle,size[i]);
        va[i]=(struct drm_amdgpu_gem_va){
            .handle=bo.out.handle, .operation=AMDGPU_VA_OP_MAP,
            .flags=AMDGPU_VM_PAGE_READABLE |
                (i ? AMDGPU_VM_PAGE_WRITEABLE : AMDGPU_VM_PAGE_EXECUTABLE),
            .va_address=0x50000000u+i*65536u, .map_size=size[i]
        };
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_VA, &va[i]));
    }
    union drm_amdgpu_bo_list list={.in={
        .operation=AMDGPU_BO_LIST_OP_CREATE, .bo_number=2,
        .bo_info_size=sizeof(entries[0]), .bo_info_ptr=(uintptr_t)entries
    }};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_BO_LIST, &list));
    uint32_t handle=list.out.list_handle;
    /* Each stage reads the previous GPU result, never the CPU reference. */
    for(unsigned stage=0;stage<3;stage++){
        const float *w=weights[stage/2];
        for(unsigned i=0;i<0x41000/4;i++) cpu[1][i]=0xcafedead;
        for(unsigned i=0;i<512;i++){
            float pair[2]={x[i],stage==1?0:w[i%256]};
            memcpy(cpu[1]+0x41000/4+2*i,pair,sizeof(pair));
            float acc=0;
            if(stage==1) acc=x[i]>0?x[i]:0;
            else for(unsigned k=0;k<16;k++) acc+=x[(i&~15u)+k]*w[16*k+i%16];
            expected[i]=acc;
        }
        uint32_t code=(uint32_t)va[0].va_address+(stage==1?0x900:0x800);
        if(!stage) {
            memcpy(cpu[0]+0x800/4,mat,sizeof(mat));
            memcpy(cpu[0]+0x900/4,relu,sizeof(relu));
        }
        /* Compute SET_SH_REG offsets relative to 0x2c00. One baseline bit per SE. */
        uint32_t packet[256]={
            0xc0067602,0x204,0,0,0,32,1,1,
            0xc0027602,0x20c,code>>8,0,
            0xc0027602,0x212,0xc0000,0x84,
            0xc0017602,0x228,0,
            0xc0017602,0x215,0,
            0xc0027602,0x240,(uint32_t)va[1].va_address,0,
            0xc0027602,0x216,1,1,
            0xc0031502,16,1,1,0x8005,0xc0db1000
        };
        memcpy(cpu[0],packet,sizeof(packet));
        __sync_synchronize();
        struct drm_amdgpu_cs_chunk_ib ib={
            .flags=AMDGPU_IB_FLAG_EMIT_MEM_SYNC,.va_start=va[0].va_address,.ib_bytes=sizeof(packet),.ip_type=AMDGPU_HW_IP_COMPUTE
        };
        struct drm_amdgpu_cs_chunk chunk={
            .chunk_id=AMDGPU_CHUNK_ID_IB,.length_dw=sizeof(ib)/4,.chunk_data=(uintptr_t)&ib
        };
        uint64_t chunks[]={(uintptr_t)&chunk};
        union drm_amdgpu_cs cs={.in={
            .ctx_id=id,.bo_list_handle=handle,.num_chunks=1,.chunks=(uintptr_t)chunks
        }};
        puts("Submitting one compute IB");
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_CS, &cs));
        printf("sequence=%llu\n",(unsigned long long)cs.out.handle);
        if (!cs.out.handle) return 7;
        struct timespec now;
        CHECK(clock_gettime(CLOCK_MONOTONIC,&now));
        union drm_amdgpu_wait_cs wait={.in={
            .handle=cs.out.handle,.ctx_id=id,.ip_type=AMDGPU_HW_IP_COMPUTE,
            .timeout=(now.tv_sec+1)*1000000000ull+now.tv_nsec
        }};
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_WAIT_CS, &wait));
        if (wait.out.status) { puts("Fence timeout"); return 8; }
        __sync_synchronize();
        for(unsigned i=0;i<512;i++){
            memcpy(&x[i],cpu[1]+2*i,sizeof(float));
            if(x[i]!=expected[i] || cpu[1][2*i+1]==0xcafedead){
                printf("stage=%u lane=%u expected=%g got=%g\n",stage,i,expected[i],x[i]);
                return 9;
            }
        }
        for(unsigned i=1024;i<0x41000/4;i++) if(cpu[1][i]!=0xcafedead) return 12;
        printf("stage=%u verified 512 FP32 outputs and guard region\n",stage);
    }
    for(unsigned i=0;i<32;i++){
        float *y=x+16*i;
        int best=0;
        for(int k=1;k<3;k++) if(y[k]>y[best]) best=k;
        if(best!=goal[i]) return 13;
    }
    list=(union drm_amdgpu_bo_list){.in={
        .operation=AMDGPU_BO_LIST_OP_DESTROY,.list_handle=handle}};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_BO_LIST, &list));
    ctx=(union drm_amdgpu_ctx){.in={.op=AMDGPU_CTX_OP_FREE_CTX,.ctx_id=id}};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_CTX, &ctx));
    for (unsigned i=0;i<2;i++) {
        va[i].operation=AMDGPU_VA_OP_UNMAP;
        va[i].flags=0;
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_VA, &va[i]));
        CHECK(munmap(cpu[i],size[i]));
        struct drm_gem_close end={.handle=entries[i].bo_handle};
        CHECK(ioctl(fd, DRM_IOCTL_GEM_CLOSE, &end));
    }
    CHECK(close(fd));
    puts("Native steering inference PASS 32/32");
    return 0;
}
