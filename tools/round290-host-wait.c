#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdint.h>
#include <time.h>
#include <stdlib.h>
#define EXPECT(op,want) do { VkResult got=(op); if(got!=(want)){fprintf(stderr,"line %d got %d expected %d\n",__LINE__,got,(int)(want)); exit(1);} }while(0)
#define VK(op) EXPECT(op,VK_SUCCESS)
#define T(x) .sType=VK_STRUCTURE_TYPE_##x
static uint64_t now(void){
 struct timespec t;
 if(clock_gettime(CLOCK_MONOTONIC,&t))abort();
 return t.tv_sec*1000000000ull+t.tv_nsec;
}
static void check_time(uint64_t start){
 uint64_t elapsed=now()-start;
 printf("elapsed_ns=%llu\n",(unsigned long long)elapsed);
 if(elapsed<120000000 || elapsed>1000000000)exit(4);
}
int main(void){
 VkApplicationInfo ai={T(APPLICATION_INFO),.apiVersion=VK_API_VERSION_1_2};
 VkInstance inst;
 VK(vkCreateInstance(&(VkInstanceCreateInfo){T(INSTANCE_CREATE_INFO),.pApplicationInfo=&ai},NULL,&inst));
 VkPhysicalDevice p;uint32_t count=1;
 VK(vkEnumeratePhysicalDevices(inst,&count,&p));
 if(count!=1)return 2;
 VkPhysicalDeviceProperties props;
 vkGetPhysicalDeviceProperties(p,&props);
 if(props.vendorID!=0x1002||props.deviceID!=0x13fd||props.apiVersion<VK_API_VERSION_1_2)return 3;
 VkPhysicalDeviceTimelineSemaphoreFeatures tf={T(PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES)};
 VkPhysicalDeviceFeatures2 features={T(PHYSICAL_DEVICE_FEATURES_2),.pNext=&tf};
 vkGetPhysicalDeviceFeatures2(p,&features);
 printf("4700S timeline=%u\n",tf.timelineSemaphore);
 float priority=1;
 VkDeviceQueueCreateInfo q={T(DEVICE_QUEUE_CREATE_INFO),.queueCount=1,.pQueuePriorities=&priority};
 VkDevice d;
 VK(vkCreateDevice(p,&(VkDeviceCreateInfo){T(DEVICE_CREATE_INFO),.queueCreateInfoCount=1,.pQueueCreateInfos=&q,.pNext=&tf},NULL,&d));
 VkFence f[2];
 for(int i=0;i<2;++i)VK(vkCreateFence(d,&(VkFenceCreateInfo){T(FENCE_CREATE_INFO),.flags=i?VK_FENCE_CREATE_SIGNALED_BIT:0},NULL,&f[i]));
 EXPECT(vkWaitForFences(d,1,f,VK_TRUE,0),VK_TIMEOUT);
 VK(vkWaitForFences(d,2,f,VK_FALSE,0));
 uint64_t start=now();
 EXPECT(vkWaitForFences(d,2,f,VK_TRUE,120000000),VK_TIMEOUT);
 check_time(start);
 EXPECT(vkGetFenceStatus(d,f[0]),VK_NOT_READY);
 VK(vkWaitForFences(d,1,&f[1],VK_TRUE,UINT64_MAX));
 if(tf.timelineSemaphore){
  VkSemaphoreTypeCreateInfo ti={T(SEMAPHORE_TYPE_CREATE_INFO),.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE};
  VkSemaphore s;
  VK(vkCreateSemaphore(d,&(VkSemaphoreCreateInfo){T(SEMAPHORE_CREATE_INFO),.pNext=&ti},NULL,&s));
  uint64_t v=1;
  VkSemaphoreWaitInfo wi={T(SEMAPHORE_WAIT_INFO),.semaphoreCount=1,.pSemaphores=&s,.pValues=&v};
  start=now();EXPECT(vkWaitSemaphores(d,&wi,120000000),VK_TIMEOUT);check_time(start);
  uint64_t actual=42;
  VK(vkGetSemaphoreCounterValue(d,s,&actual));if(actual!=0)return 5;
  VK(vkSignalSemaphore(d,&(VkSemaphoreSignalInfo){T(SEMAPHORE_SIGNAL_INFO),.semaphore=s,.value=1}));
  VK(vkWaitSemaphores(d,&wi,0));
  vkDestroySemaphore(d,s,NULL);
 }
 for(int i=0;i<2;i++)vkDestroyFence(d,f[i],NULL);
 vkDestroyDevice(d,NULL);vkDestroyInstance(inst,NULL);
 puts("PASS host waits");
}
