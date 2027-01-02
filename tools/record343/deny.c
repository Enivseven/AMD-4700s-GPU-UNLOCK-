/* One-process, inherited no-submit guard for the x86-64 recording worker. */
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <errno.h>
#include <stddef.h>
#include <unistd.h>
#include <stdio.h>
#include <amdgpu_drm.h>
int main(int argc,char **argv){
 if(argc<2)return 2;
 const unsigned request=DRM_IOCTL_AMDGPU_CS & 0xffff;
 struct sock_filter f[]={
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_X86_64,1,0),
  BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_ioctl,0,4),
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[1])),
  BPF_STMT(BPF_ALU|BPF_AND|BPF_K,0xffff),
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,request,0,1),
  BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM),
  BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW)
 };
 struct sock_fprog prog={.len=sizeof(f)/sizeof(f[0]),.filter=f};
 if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)||prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&prog))return 3;
 if(ioctl(-1,DRM_IOCTL_AMDGPU_CS,NULL)!=-1||errno!=EPERM)return 4;
 if(ioctl(-1,DRM_IOCTL_AMDGPU_INFO,NULL)!=-1||errno!=EBADF)return 5;
 fprintf(stderr,"RECORD342 submission filter active\n");
 execv(argv[1],argv+1);
 return 6;
}
