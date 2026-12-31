/* Export one GTT page from the 4700S and import it into the display GPU.
 * This only verifies object sharing and CPU access, not scanout or GPU execution.
 */
#include <drm/amdgpu_drm.h>
#include <linux/dma-buf.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#define CHECK(expr) do { if ((expr)<0) { perror(#expr); return 1; } } while (0)
int main(int argc, char **argv)
{
    if (argc!=3) return 2;
    setbuf(stdout, NULL);
    int src=open(argv[1],O_RDWR|O_CLOEXEC);
    CHECK(src);
    int dst=open(argv[2],O_RDWR|O_CLOEXEC);
    CHECK(dst);
    char a[64]={0}, b[64]={0};
    struct drm_version va={.name=a,.name_len=63},vb={.name=b,.name_len=63};
    CHECK(ioctl(src,DRM_IOCTL_VERSION,&va));
    CHECK(ioctl(dst,DRM_IOCTL_VERSION,&vb));
    if (strcmp(a,"amdgpu") || strcmp(b,"nouveau")) return 3;
    struct drm_amdgpu_info_device info={0};
    struct drm_amdgpu_info req={.query=AMDGPU_INFO_DEV_INFO,
        .return_pointer=(uintptr_t)&info,.return_size=sizeof(info)};
    CHECK(ioctl(src,DRM_IOCTL_AMDGPU_INFO,&req));
    if (info.device_id!=0x13fd) return 4;
    union drm_amdgpu_gem_create bo={.in={.bo_size=4096,.alignment=4096,
        .domains=AMDGPU_GEM_DOMAIN_GTT}};
    CHECK(ioctl(src,DRM_IOCTL_AMDGPU_GEM_CREATE,&bo));
    struct drm_prime_handle out={.handle=bo.out.handle,.flags=DRM_CLOEXEC|DRM_RDWR};
    CHECK(ioctl(src,DRM_IOCTL_PRIME_HANDLE_TO_FD,&out));
    uint32_t *p=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,out.fd,0);
    if (p==MAP_FAILED) { perror("source dma-buf mmap"); return 5; }
    struct dma_buf_sync sync={.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE};
    CHECK(ioctl(out.fd,DMA_BUF_IOCTL_SYNC,&sync));
    for (unsigned i=0;i<1024;i++) p[i]=0x470013fdU^i;
    sync.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE;
    CHECK(ioctl(out.fd,DMA_BUF_IOCTL_SYNC,&sync));
    struct drm_prime_handle in={.fd=out.fd};
    CHECK(ioctl(dst,DRM_IOCTL_PRIME_FD_TO_HANDLE,&in));
    puts("Nouveau imported AMDGPU GEM object");
    struct drm_prime_handle back={.handle=in.handle,.flags=DRM_CLOEXEC|DRM_RDWR};
    CHECK(ioctl(dst,DRM_IOCTL_PRIME_HANDLE_TO_FD,&back));
    uint32_t *q=mmap(NULL,4096,PROT_READ,MAP_SHARED,back.fd,0);
    if (q==MAP_FAILED) { perror("returned dma-buf mmap"); return 6; }
    sync.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ;
    CHECK(ioctl(back.fd,DMA_BUF_IOCTL_SYNC,&sync));
    unsigned wrong=0;
    for (unsigned i=0;i<1024;i++) wrong+=q[i]!=(0x470013fdU^i);
    sync.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ;
    CHECK(ioctl(back.fd,DMA_BUF_IOCTL_SYNC,&sync));
    CHECK(munmap(q,4096));
    CHECK(munmap(p,4096));
    CHECK(close(back.fd));
    CHECK(close(out.fd));
    CHECK(close(dst));
    CHECK(close(src));
    printf("AMDGPU to Nouveau to CPU, 1024 words checked, %u wrong\n",wrong);
    return wrong!=0;
}
