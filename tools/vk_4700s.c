#include <unistd.h>
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef LANE
#include "lane.h"
#else
#include "steering.h"
#endif
#define VK(call) do{ VkResult r=(call); if(r!=VK_SUCCESS){fprintf(stderr,"%s returned %d\n",#call,r);return 1;} }while(0)
#ifdef LANE
typedef struct {int32_t points[24]; uint32_t atlas[1024],pixels[12288],guard[64];} Data;
static Data ref;
static int load_frame(void){
    if(fread(&ref,1,offsetof(Data,pixels),stdin)!=offsetof(Data,pixels))return 0;
    for(unsigned j=0;j<24;j++)if(ref.points[j]<0 || ref.points[j]>256)return 0;
    return 1;
}
#else
typedef struct {float w[256],v[256],x[512],h[512],y[512];uint32_t guard[64];} Data;
static Data ref;
static int goal[32];
static void reference(void){
    if(fread(&ref,1,2048,stdin)!=2048 || fgetc(stdin)!=EOF)exit(4);
    int row=0;
    for(int mask=0;mask<32 && row<32;mask++){
        if(__builtin_popcount(mask)!=3)continue;
        for(int lane=0;lane<5 && row<32;lane++,row++){
            float *x=ref.x+row*16,*h=ref.h+row*16,*y=ref.y+row*16;
            int best=10;
            x[lane]=x[10]=1;
            for(int j=0;j<5;j++){
                if(mask&(1<<j))x[j+5]=1;
                else if(abs(j-lane)<abs(best-lane))best=j;
            }
            goal[row]=1+(best>lane)-(best<lane);
            for(int j=0;j<16;j++){
                for(int k=0;k<16;k++)h[j]+=x[k]*ref.w[k*16+j];
                if(h[j]<0)h[j]=0;
            }
            for(int j=0;j<16;j++)for(int k=0;k<16;k++)y[j]+=h[k]*ref.v[k*16+j];
        }
    }
}
#endif
int main(int argc,char **argv){
    setbuf(stdout,NULL);
    if(argc!=2)return 2;
    int cpu=!strcmp(argv[1],"cpu-check"), probe=!strcmp(argv[1],"probe");
    if(!cpu && !probe && strcmp(argv[1],"gpu"))return 2;
#ifdef LANE
    if(!probe && !load_frame())return 11;
#else
    if(!probe)reference();
#endif
    VkInstance instance;
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    VK(vkCreateInstance(&ci,NULL,&instance));
    VkPhysicalDevice devs[16];
    uint32_t n=16;
    VK(vkEnumeratePhysicalDevices(instance,&n,devs));
    if(!n)return 3;
    for(uint32_t idx=0;idx<n;idx++){VkPhysicalDeviceProperties found; vkGetPhysicalDeviceProperties(devs[idx],&found); fprintf(stderr,"device[%u]=%04x:%04x %s\n",idx,found.vendorID,found.deviceID,found.deviceName);}
    VkPhysicalDevice p=devs[0];
    VkPhysicalDeviceProperties props;
    vkGetPhysicalDeviceProperties(p,&props);
    fprintf(stderr,"Vulkan first device %04x:%04x %s\n",props.vendorID,props.deviceID,props.deviceName);
    if(cpu ? props.deviceType!=VK_PHYSICAL_DEVICE_TYPE_CPU :
       (props.vendorID!=0x1002 || props.deviceID!=0x13fd || props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU))return 3;
    VkQueueFamilyProperties queues[32];
    n=32;
    vkGetPhysicalDeviceQueueFamilyProperties(p,&n,queues);
    uint32_t q=0;
    for(;q<n;q++)if(queues[q].queueCount && (queues[q].queueFlags&VK_QUEUE_COMPUTE_BIT))break;
    if(q==n)return 5;
    fprintf(stderr,"compute family=%u queues=%u flags=%#x\n",q,queues[q].queueCount,queues[q].queueFlags);
    if(probe){vkDestroyInstance(instance,NULL);return 0;}
    float priority=0.5f;
    VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=q,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VkDevice d;
    VK(vkCreateDevice(p,&di,NULL,&d));
    VkQueue queue;
    vkGetDeviceQueue(d,q,0,&queue);
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=sizeof(Data),.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
    VkBuffer b;
    VK(vkCreateBuffer(d,&bi,NULL,&b));
    VkMemoryRequirements req;
    vkGetBufferMemoryRequirements(d,b,&req);
    VkPhysicalDeviceMemoryProperties mem;
    vkGetPhysicalDeviceMemoryProperties(p,&mem);
    uint32_t i=0,flags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    for(;i<mem.memoryTypeCount;i++)if((req.memoryTypeBits&(1u<<i)) && (mem.memoryTypes[i].propertyFlags&flags)==flags)break;
    if(i==mem.memoryTypeCount)return 6;
    VkMemoryAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=i};
    VkDeviceMemory m;
    VK(vkAllocateMemory(d,&ai,NULL,&m));
    VK(vkBindBufferMemory(d,b,m,0));
    void *ptr;
    VK(vkMapMemory(d,m,0,sizeof(Data),0,&ptr));
    Data *data=ptr;
    memset(data,0xff,sizeof(Data));
#ifndef LANE
    memcpy(data,&ref,4096);
#endif
    VkDescriptorSetLayoutBinding binding={.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT};
    VkDescriptorSetLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=1,.pBindings=&binding};
    VkDescriptorSetLayout layout;
    VK(vkCreateDescriptorSetLayout(d,&li,NULL,&layout));
    VkDescriptorPoolSize ps={VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};
    VkDescriptorPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&ps};
    VkDescriptorPool pool;
    VK(vkCreateDescriptorPool(d,&pi,NULL,&pool));
    VkDescriptorSetAllocateInfo si={.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&layout};
    VkDescriptorSet set;
    VK(vkAllocateDescriptorSets(d,&si,&set));
    VkDescriptorBufferInfo buf={b,0,sizeof(Data)};
    VkWriteDescriptorSet write={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&buf};
    vkUpdateDescriptorSets(d,1,&write,0,NULL);
    VkPipelineLayoutCreateInfo pli={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=1,.pSetLayouts=&layout};
    VkPipelineLayout pl;
    VK(vkCreatePipelineLayout(d,&pli,NULL,&pl));
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(steering),.pCode=steering};
    VkShaderModule shader;
    VK(vkCreateShaderModule(d,&mi,NULL,&shader));
    VkComputePipelineCreateInfo pc={.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO,.stage={.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=shader,.pName="main"},.layout=pl};
    VkPipeline pipeline;
    VK(vkCreateComputePipelines(d,VK_NULL_HANDLE,1,&pc,NULL,&pipeline));
    VkCommandPoolCreateInfo cpi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=q};
    VkCommandPool cp;
    VK(vkCreateCommandPool(d,&cpi,NULL,&cp));
    VkCommandBufferAllocateInfo cbai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=cp,.commandBufferCount=1};
    VkCommandBuffer cb;
    VK(vkAllocateCommandBuffers(d,&cbai,&cb));
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    VK(vkBeginCommandBuffer(cb,&begin));
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,NULL);
#ifdef LANE
    vkCmdDispatch(cb,16,1,1);
#else
    vkCmdDispatch(cb,1,1,1);
#endif
    VkMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,NULL,0,NULL);
    VK(vkEndCommandBuffer(cb));
    VkFence fence;
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK(vkCreateFence(d,&fi,NULL,&fence));
    VkSubmitInfo sub={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
#ifdef LANE
    unsigned frames=0;
    do{
        if(frames) VK(vkResetFences(d,1,&fence));
        memcpy(data,&ref,offsetof(Data,pixels));
        memset(data->pixels,0,sizeof(data->pixels));
        VK(vkQueueSubmit(queue,1,&sub,fence));
        VK(vkWaitForFences(d,1,&fence,VK_TRUE,2000000000ull));
        if(memcmp(data,&ref,offsetof(Data,pixels)))return 7;
        for(i=0;i<64;i++)if(data->guard[i]!=UINT32_MAX)return 8;
        for(i=0;i<12288;i++)if((data->pixels[i]>>24)!=255)return 9;
        if(fwrite(data->pixels,1,sizeof(data->pixels),stdout)!=sizeof(data->pixels))return 12;
        frames++;
        usleep(400000);
    }while(frames<32 && load_frame());
#else
    puts("Submitting one Vulkan workgroup");
    VK(vkQueueSubmit(queue,1,&sub,fence));
    VK(vkWaitForFences(d,1,&fence,VK_TRUE,2000000000ull));
    if(memcmp(data,&ref,4096))return 7;
    for(i=0;i<64;i++)if(data->guard[i]!=UINT32_MAX)return 8;
    for(i=0;i<512;i++)if(data->h[i]!=ref.h[i] || data->y[i]!=ref.y[i]){
        printf("mismatch at %u h=%g/%g y=%g/%g\n",i,data->h[i],ref.h[i],data->y[i],ref.y[i]);return 9;
    }
    for(i=0;i<32;i++){
        float *y=data->y+16*i;
        int best=0;
        for(int j=1;j<3;j++)if(y[j]>y[best])best=j;
        if(best!=goal[i])return 10;
    }
#endif
    vkDestroyFence(d,fence,NULL);
    vkDestroyCommandPool(d,cp,NULL);
    vkDestroyPipeline(d,pipeline,NULL);
    vkDestroyShaderModule(d,shader,NULL);
    vkDestroyPipelineLayout(d,pl,NULL);
    vkDestroyDescriptorPool(d,pool,NULL);
    vkDestroyDescriptorSetLayout(d,layout,NULL);
    vkUnmapMemory(d,m);
    vkDestroyBuffer(d,b,NULL);
    vkFreeMemory(d,m,NULL);
    vkDestroyDevice(d,NULL);
    vkDestroyInstance(instance,NULL);
#ifdef LANE
    fprintf(stderr,"GPU frames=%u\n",frames);
#else
    printf("%s PASS 1024 FP32 values, 32/32 decisions, guards intact\n",cpu?"CPU control":"4700S Vulkan");
#endif
    return 0;
}
