/* Standard AMDGPU render-node compute queue smoke test. One memory write, no shader. */
#include <drm/amdgpu_drm.h>
#include <time.h>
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
static uint32_t *map(int fd, uint32_t handle)
{
    union drm_amdgpu_gem_mmap req = { .in.handle = handle };
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_MMAP, &req));
    void *p = mmap(NULL, 4096, PROT_READ|PROT_WRITE, MAP_SHARED, fd, req.out.addr_ptr);
    if (p == MAP_FAILED) { perror("mmap"); exit(1); }
    return p;
}
int main(int argc, char **argv)
{
    if (argc != 3 || (strcmp(argv[2],"info") && strcmp(argv[2],"submit")))
        return 2;
    setbuf(stdout, NULL);
    int fd = open(argv[1], O_RDWR|O_CLOEXEC);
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
    if (!strcmp(argv[2],"info")) return close(fd);
    union drm_amdgpu_ctx ctx={.in.op=AMDGPU_CTX_OP_ALLOC_CTX};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_CTX, &ctx));
    uint32_t id=ctx.out.alloc.ctx_id;
    struct drm_amdgpu_bo_list_entry entries[2]={0};
    struct drm_amdgpu_gem_va va[2]={0};
    uint32_t *cpu[2];
    for (unsigned i=0; i<2; i++) {
        union drm_amdgpu_gem_create bo={
            .in={.bo_size=4096,.alignment=4096,.domains=AMDGPU_GEM_DOMAIN_GTT}
        };
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_CREATE, &bo));
        entries[i].bo_handle=bo.out.handle;
        cpu[i]=map(fd,bo.out.handle);
        va[i]=(struct drm_amdgpu_gem_va){
            .handle=bo.out.handle, .operation=AMDGPU_VA_OP_MAP,
            .flags=AMDGPU_VM_PAGE_READABLE |
                (i ? AMDGPU_VM_PAGE_WRITEABLE : AMDGPU_VM_PAGE_EXECUTABLE),
            .va_address=0x50000000u+i*65536u, .map_size=4096
        };
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_VA, &va[i]));
    }
    union drm_amdgpu_bo_list list={.in={
        .operation=AMDGPU_BO_LIST_OP_CREATE, .bo_number=2,
        .bo_info_size=sizeof(entries[0]), .bo_info_ptr=(uintptr_t)entries
    }};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_BO_LIST, &list));
    uint32_t handle=list.out.list_handle;
    const unsigned slot=128;
    const uint32_t marker=0x47000177;
    for (unsigned i=0;i<1024;i++) cpu[1][i]=0x12340000u+i;
    /* WRITE_DATA to memory with WR_CONFIRM, then a 3-dword NOP. */
    uint32_t packet[8]={0xc0033700,0x00100500,
        (uint32_t)(va[1].va_address+4*slot),0,marker,0xc0011000,0,0};
    memcpy(cpu[0],packet,sizeof(packet));
    __sync_synchronize();
    struct drm_amdgpu_cs_chunk_ib ib={
        .va_start=va[0].va_address,.ib_bytes=sizeof(packet),.ip_type=AMDGPU_HW_IP_COMPUTE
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
    for (unsigned i=0;i<1024;i++) {
        uint32_t value=((volatile uint32_t *)cpu[1])[i];
        if (value!=(i==slot ? marker : 0x12340000u+i)) {
            printf("Mismatch word=%u value=%#x\n",i,value);
            return 9;
        }
    }
    puts("Fence complete, GPU marker and 1023 guards correct");
    list=(union drm_amdgpu_bo_list){.in={
        .operation=AMDGPU_BO_LIST_OP_DESTROY,.list_handle=handle}};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_BO_LIST, &list));
    ctx=(union drm_amdgpu_ctx){.in={.op=AMDGPU_CTX_OP_FREE_CTX,.ctx_id=id}};
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_CTX, &ctx));
    for (unsigned i=0;i<2;i++) {
        va[i].operation=AMDGPU_VA_OP_UNMAP;
        va[i].flags=0;
        CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_VA, &va[i]));
        CHECK(munmap(cpu[i],4096));
        struct drm_gem_close end={.handle=entries[i].bo_handle};
        CHECK(ioctl(fd, DRM_IOCTL_GEM_CLOSE, &end));
    }
    CHECK(close(fd));
    puts("Native compute write PASS");
    return 0;
}
