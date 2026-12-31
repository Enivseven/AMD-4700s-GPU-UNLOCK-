// SPDX-License-Identifier: MIT
// Native Linux DRM diagnostic client. Build with cc -O2 -Wall -o cyan-add round136-client.c
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
struct version {
    int major, minor, patch;
    size_t name_len; char *name;
    size_t date_len; char *date;
    size_t desc_len; char *desc;
};
struct add { uint32_t version, count, x[512], y[512], result[512]; };
#define ADD _IOWR('d', 0x40, struct add)
static int open_node(const char *node)
{
    char name[64] = {0};
    struct version v = {.name=name,.name_len=sizeof(name)-1};
    int fd = open(node,O_RDWR|O_CLOEXEC);
    if (fd < 0) { perror("open"); exit(1); }
    if (ioctl(fd,_IOWR('d',0,struct version),&v) || v.major!=1 ||
        strcmp(name,"cyan_compute")) {
        fprintf(stderr,"Expected cyan_compute v1\n"); exit(1);
    }
    return fd;
}
int main(int argc,char **argv)
{
    if (argc!=2) { fprintf(stderr,"usage: cyan-add /dev/dri/renderD...\n"); return 2; }
    int fd[2]={open_node(argv[1]),open_node(argv[1])};
    struct add a={.version=1,.count=511};
    if (ioctl(fd[0],ADD,&a)!=-1 || errno!=EINVAL) return 3;
    a.count=512; a.version=2;
    if (ioctl(fd[0],ADD,&a)!=-1 || errno!=EINVAL) return 4;
    a.version=1;
    if (ioctl(fd[0],_IOWR('d',0x40,uint32_t),&a)!=-1 || errno!=ENOTTY) return 5;
    for (unsigned j=0;j<8;j++) {
        struct add original;
        for (unsigned i=0;i<512;i++) {
            a.x[i]=0x9e3779b9u*(i+1) ^ (j*0x85ebca6bu);
            a.y[i]=0x7f4a7c15u*(i+j+7);
            a.result[i]=~(a.x[i]+a.y[i]);
        }
        a.x[0]=UINT32_MAX; a.y[0]=1; a.result[0]=123;
        a.x[1]=0xcafedeadu; a.y[1]=0; a.result[1]=456;
        original=a;
        if (ioctl(fd[j%2],ADD,&a)) { perror("GPU add"); return 6; }
        for (unsigned i=0;i<512;i++)
            if (a.result[i]!=original.x[i]+original.y[i]) return 7;
        printf("batch %u verified 512 sums\n",j+1);
        fflush(stdout);
        usleep(500000);
    }
    close(fd[0]); close(fd[1]);
    return 0;
}
