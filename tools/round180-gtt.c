#include <drm/amdgpu_drm.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
int main(int argc, char **argv){
    if(argc!=2 || !geteuid())return 2;
    int fd=open(argv[1],O_RDWR|O_CLOEXEC);
    if(fd<0){perror("render node");return 3;}
    union drm_amdgpu_gem_create a={.in={.bo_size=4096,.alignment=4096,.domains=AMDGPU_GEM_DOMAIN_GTT}};
    if(ioctl(fd,DRM_IOCTL_AMDGPU_GEM_CREATE,&a)){perror("GTT");return 4;}
    struct drm_amdgpu_gem_op op={.handle=a.out.handle,.op=AMDGPU_GEM_OP_SET_PLACEMENT,.value=AMDGPU_GEM_DOMAIN_VRAM};
    if(ioctl(fd,DRM_IOCTL_AMDGPU_GEM_OP,&op)!=-1 || errno!=EOPNOTSUPP)return 5;
    a=(union drm_amdgpu_gem_create){.in={.bo_size=4096,.alignment=4096,.domains=AMDGPU_GEM_DOMAIN_VRAM}};
    if(ioctl(fd,DRM_IOCTL_AMDGPU_GEM_CREATE,&a)!=-1 || errno!=EOPNOTSUPP)return 6;
    if(close(fd)) return 7;
    puts("GTT allocation passed, VRAM and placement changes refused");
}
