/* Standard AMDGPU render-node memory smoke test. No command submission. */
#include <drm/amdgpu_drm.h>
#include <errno.h>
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
    if (argc != 3 || (strcmp(argv[2],"info") && strcmp(argv[2],"memory")))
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
    if (!strcmp(argv[2],"info")) return close(fd);
    union drm_amdgpu_gem_create bo = {
        .in = {.bo_size=4096, .alignment=4096, .domains=AMDGPU_GEM_DOMAIN_GTT}
    };
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_CREATE, &bo));
    uint32_t *p = map(fd, bo.out.handle);
    for (unsigned i=0; i<1024; ++i) p[i] = 0x71abc000u ^ i;
    struct drm_amdgpu_gem_va va = {
        .handle=bo.out.handle,.operation=AMDGPU_VA_OP_MAP,
        .flags=AMDGPU_VM_PAGE_READABLE|AMDGPU_VM_PAGE_WRITEABLE,
        .va_address=0x50000000,.map_size=4096
    };
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_VA, &va));
    puts("GTT allocation, CPU mmap and per-file VA map OK");
    struct drm_prime_handle share = { .handle=bo.out.handle, .flags=DRM_CLOEXEC|DRM_RDWR };
    CHECK(ioctl(fd, DRM_IOCTL_PRIME_HANDLE_TO_FD, &share));
    int other = open(argv[1], O_RDWR|O_CLOEXEC);
    CHECK(other);
    struct drm_prime_handle import = { .fd=share.fd };
    CHECK(ioctl(other, DRM_IOCTL_PRIME_FD_TO_HANDLE, &import));
    uint32_t *q = map(other,import.handle);
    for (unsigned i=0; i<1024; ++i)
        if (q[i] != (0x71abc000u ^ i)) return 5;
    q[511] = 0x470013fd;
    if (p[511]!=0x470013fd) return 6;
    puts("PRIME dma-buf shared across two file descriptors, bidirectional check OK");
    CHECK(munmap(q,4096));
    CHECK(close(other));
    CHECK(close(share.fd));
    va.operation=AMDGPU_VA_OP_UNMAP;
    va.flags=0;
    CHECK(ioctl(fd, DRM_IOCTL_AMDGPU_GEM_VA, &va));
    CHECK(munmap(p,4096));
    struct drm_gem_close end = { .handle=bo.out.handle };
    CHECK(ioctl(fd, DRM_IOCTL_GEM_CLOSE, &end));
    CHECK(close(fd));
    puts("VA unmap and GEM close OK");
    return 0;
}
