#include <unistd.h>
#include <vulkan/vulkan.h>
#include "select.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "digits.h"
#include <math.h>
#include <stddef.h>

#define VK(call) do{ VkResult r=(call); if(r!=VK_SUCCESS){fprintf(stderr,"%s returned %d\n",#call,r);return 1;} }while(0)

typedef struct {
    float w[65][32],v[33][10],x[32][64],h[32][32],y[32][10];
    uint32_t guard[64];
} Data;
static Data ref;
static void reference(void){
    for(unsigned r=0;r<32;r++){
        for(int j=0;j<32;j++){
            float a=0;
            for(int k=0;k<64;k++)a+=ref.x[r][k]*ref.w[k][j];
            ref.h[r][j]=fmaxf(a+ref.w[64][j],0);
        }
        for(int j=0;j<10;j++){
            float a=0;
            for(int k=0;k<32;k++)a+=ref.h[r][k]*ref.v[k][j];
            ref.y[r][j]=a+ref.v[32][j];
        }
    }
}
static int best(const float *y){
    int n=0;
    for(int j=1;j<10;j++)if(y[j]>y[n])n=j;
    return n;
}
int main(int argc,char **argv){
    setbuf(stdout,NULL);
    if(argc!=3)return 2;
    if(strcmp(argv[2],"first"))return 2;
    int cpu=!strcmp(argv[1],"cpu-check"),bc=0;
    if(!cpu && strcmp(argv[1],"gpu"))return 2;
    int passes=getchar();
    if(passes<1 || passes>6)return 20;
    int seconds=getchar();
    if(seconds<0 || (seconds>>passes) || (seconds&1) ||
       (seconds&(seconds>>1)) || (seconds&(1<<(passes-1))))return 20;
    float stage[32][64]={0};
    float next[5][2410];
    _Static_assert(offsetof(Data,x)==sizeof(next[0]),"bad matrix size");
    if (fread(&ref,1,offsetof(Data,h),stdin)!=offsetof(Data,h))return 20;
    _Static_assert(offsetof(Data,h)==4458*4,"bad input size");
    if(fread(next,sizeof(next[0]),passes-1,stdin)!=(size_t)(passes-1))return 20;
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
       (props.vendorID!=0x1002 || props.deviceID!=(bc?0x13feu:0x13fdu) || props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU))return 3;
    VkQueueFamilyProperties queues[32];
    n=32;
    vkGetPhysicalDeviceQueueFamilyProperties(p,&n,queues);
    uint32_t q=compute_family(queues,n,!cpu && !bc);
    if(q==n)return 5;
    fprintf(stderr,"compute family=%u queues=%u flags=%#x\n",q,queues[q].queueCount,queues[q].queueFlags);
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
    VkShaderModuleCreateInfo mi={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(digits),.pCode=digits};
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
    vkCmdDispatch(cb,1,1,1);

    VkMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,NULL,0,NULL);
    VK(vkEndCommandBuffer(cb));
    VkFence fence;
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK(vkCreateFence(d,&fi,NULL,&fence));
    VkSubmitInfo sub={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
    for(int pass=0;pass<passes;pass++){
        if(pass){
            VK(vkResetFences(d,1,&fence));
            memcpy(&ref,next[pass-1],sizeof(next[0]));
            if(!(seconds & (1<<pass)))
                memcpy(ref.x,stage,sizeof(stage));
        }
        reference();
        memset(data,0xff,sizeof(*data));
        memcpy(data,&ref,offsetof(Data,h));
        printf("submit batch=%d\n",pass);
        if (!cpu && getchar()!='C')return 22;
        VK(vkQueueSubmit(queue,1,&sub,fence));
        VK(vkWaitForFences(d,1,&fence,VK_TRUE,2000000000ull));
        if(memcmp(data,&ref,offsetof(Data,h)))return 7;
        for(i=0;i<64;i++)if(data->guard[i]!=UINT32_MAX)return 8;
        for(unsigned r=0;r<32;r++){
            for(int j=0;j<32;j++)if(!isfinite(data->h[r][j])||data->h[r][j]!=ref.h[r][j])return 9;
            for(int j=0;j<10;j++)if(!isfinite(data->y[r][j])||data->y[r][j]!=ref.y[r][j])return 10;
            int k=best(data->y[r]);
            if(k!=best(ref.y[r]))return 11;
        }
        printf("complete batch=%d checked=1344 guards=64\n",pass);
        if(pass+1<passes){
            int offset=(seconds & (1<<pass)) ? 32 : 0;
            if(!offset)memset(stage,0,sizeof(stage));
            for(unsigned r=0;r<32;r++)
                memcpy(stage[r]+offset,data->h[r],sizeof(data->h[r]));
            continue;
        }
        for(unsigned r=0;r<32;r++){
            printf("row %u",r);
            for(unsigned j=0;j<10;j++)printf(" %a",(double)data->y[r][j]);
            putchar('\n');
        }
    }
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
    return 0;
}
