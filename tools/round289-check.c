#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <limits.h>
#include <errno.h>
typedef uint64_t u64;
struct pci_dev { unsigned int device; };
struct amdgpu_device { struct pci_dev *pdev; bool bound; };
struct amdgpu_ring;
struct dma_fence {int x;};
struct dma_resv {int x;};
static struct dma_fence f;
static struct dma_resv r;
static unsigned long jiffies,delay,record[110],budget;
static unsigned int calls,trip,finish;
static bool faulted,reservation;
static long outcome;
#define DMA_RESV_USAGE_READ 9
#define min(x,y) ((x)<(y)?(x):(y))
#define min_t(t,x,y) min((t)(x),(t)(y))
#define msecs_to_jiffies(ms) (((ms)*HZ+999UL)/1000UL)
bool native199_binding(struct amdgpu_device *a){return a->bound;}
bool native198_faulted(struct amdgpu_device *a){assert(a->bound);return faulted;}
static unsigned long amdgpu_gem_timeout(u64 end){assert(end==12345);return budget;}
static long wait_sim(unsigned long slice){
 assert(calls<110);
 record[calls++]=slice;
 jiffies+=slice+delay;
 if(calls==trip)faulted=true;
 return calls==finish?outcome:0;
}
static long dma_fence_wait_timeout(struct dma_fence *v,bool intr,unsigned long n){
 assert(!reservation&&v==&f&&intr);return wait_sim(n);
}
static long dma_resv_wait_timeout(struct dma_resv *v,int usage,bool intr,unsigned long n){
 assert(reservation&&v==&r&&intr&&usage==DMA_RESV_USAGE_READ);return wait_sim(n);
}
#include "native289_wait.h"
static unsigned int cases;
static void check(unsigned path,bool bound,unsigned device,unsigned long start,
                  unsigned long requested,unsigned long left,unsigned long oversleep,
                  unsigned at,unsigned done,long result,long expected,unsigned count){
 struct pci_dev pci={device};struct amdgpu_device a={&pci,bound};
 reservation=path;faulted=!at;trip=at;finish=done;outcome=result;calls=0;
 jiffies=start;budget=left;delay=oversleep;
 long rc=native289_wait(&a,path?NULL:&f,path?&r:NULL,requested,12345);
 assert(rc==expected && calls==count);
 unsigned long spent=0;
 for(unsigned i=0;i<calls;i++){
  if(bound&&device==0x13fd){
   assert(record[i]<=msecs_to_jiffies(50));
   assert(record[i]<=min(requested,left)-spent);
  }else assert(record[i]==requested);
  spent+=record[i]+oversleep;
 }
 ++cases;
}
int main(void){
 const unsigned long q=msecs_to_jiffies(50);
 for(unsigned path=0;path<2;path++)for(unsigned wrap=0;wrap<2;wrap++){
  const unsigned long start=wrap?ULONG_MAX-q/2:200;
#define RUN(req,left,delay,trip,done,out,exp,n) check(path,true,0x13fd,start,req,left,delay,trip,done,out,exp,n)
  RUN(0,0,0,999,0,0,0,1);
  RUN(0,0,0,999,1,1,1,1);
  RUN(5*q,0,0,999,0,0,0,1);
  RUN(1,q,0,999,0,0,0,1);
  RUN(5*q,5*q,0,0,0,0,-EIO,0);
  RUN(5*q,5*q,0,2,0,0,-EIO,2);
  RUN(5*q,5*q,0,2,2,-EINTR,-EINTR,2);
  RUN(5*q,5*q,0,999,3,1,1,3);
  RUN(5*q,5*q,0,999,3,-EINVAL,-EINVAL,3);
  RUN(5*q,5*q,4*q,999,0,0,0,1);
  RUN(5*q,3*q,1,999,0,0,0,3);
  RUN(100*q,100*q,0,999,0,0,0,100);
  check(path,false,0x13fd,start,5*q,1,0,0,0,0,0,1);
  check(path,true,0x13fe,start,5*q,1,0,0,0,0,0,1);
  for(unsigned i=1;i<=5*q;i++){
    RUN(i,5*q,0,999,0,0,0,(i+q-1)/q);
    RUN(5*q,i,0,999,0,0,0,(i+q-1)/q);
  }
 }
 printf("PASS HZ=%d cases=%u\n",HZ,cases);
}
