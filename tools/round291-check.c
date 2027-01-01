#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include <errno.h>
#include <vulkan/vulkan.h>
struct radv_device {int vk,local_fd;};
static struct radv_device sim;
static uint64_t now,delay,record[10];
static int calls,trip,finish,lost,checks;
static VkResult result;
static bool timeline;
static VkFence fence;
static VkSemaphoreWaitInfo info;
#define VK_FROM_HANDLE(type,name,h) struct type *name=&sim
#define radv_device_physical(x) (x)
#define MIN2(a,b) ((a)<(b)?(a):(b))
#define debug_get_bool_option(name,d) false
static uint64_t os_time_get_nano(void){return now;}
static bool cyan262_active(int fd){assert(fd==7);checks++;return calls<trip;}
static VkResult vk_device_set_lost(int *dev,const char *why){
 assert(dev==&sim.vk&&why);lost++;return VK_ERROR_DEVICE_LOST;
}
static VkResult step(uint64_t slice){
 assert(calls<10&&slice<=50000000);
 record[calls++]=slice;
 if(calls==finish)return result;
 now+=slice+delay;
 return VK_TIMEOUT;
}
static VkResult vk_common_WaitForFences(VkDevice d,uint32_t n,const VkFence *fs,VkBool32 all,uint64_t t){
 assert(!timeline&&n==1&&fs==&fence&&all);return step(t);
}
static VkResult vk_common_WaitSemaphores(VkDevice d,const VkSemaphoreWaitInfo *s,uint64_t t){
 assert(timeline&&s==&info);return step(t);
}
#include "body.inc"
static void run(int fault,int done,VkResult reply,uint64_t timeout,uint64_t lag,VkResult expected,int count){
 calls=lost=checks=0;trip=fault;finish=done;result=reply;now=100;delay=lag;
 VkResult rc=timeline?cyan290_semaphores(NULL,&info,timeout):cyan290_fences(NULL,1,&fence,true,timeout);
 assert(rc==expected&&count==calls&&lost==(expected==VK_ERROR_DEVICE_LOST));
 uint64_t sum=0;
 for(int i=0;i<calls;i++){sum+=record[i];assert(sum<=timeout);}
 assert(checks>=1);
}
int main(void){
 sim.local_fd=7;
 for(int t=0;t<2;t++){
  timeline=t;
  run(0,0,0,UINT64_MAX,0,VK_ERROR_DEVICE_LOST,0);
  run(1,0,0,UINT64_MAX,0,VK_ERROR_DEVICE_LOST,1);
  run(2,2,VK_SUCCESS,UINT64_MAX,0,VK_ERROR_DEVICE_LOST,2);
  run(8,3,VK_SUCCESS,UINT64_MAX,0,VK_SUCCESS,3);
  run(8,1,VK_ERROR_OUT_OF_HOST_MEMORY,UINT64_MAX,0,VK_ERROR_OUT_OF_HOST_MEMORY,1);
  run(8,0,0,0,0,VK_TIMEOUT,1);
  run(8,1,VK_SUCCESS,0,0,VK_SUCCESS,1);
  run(8,0,0,120000000,0,VK_TIMEOUT,3);assert(record[2]==20000000);
  run(8,0,0,120000000,15000000,VK_TIMEOUT,3);assert(record[1]==50000000&&record[2]==0);
  run(8,0,0,120000000,30000000,VK_TIMEOUT,2);assert(record[1]==40000000);
 }
 puts("PASS 20 simulated Vulkan waits");
}
