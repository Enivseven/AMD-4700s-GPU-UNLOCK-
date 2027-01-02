#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>
#define CHECK(x) do {VkResult res=(x);if(res){fprintf(stderr,"line %d result %d\n",__LINE__,res);exit(1);}}while(0)
static VkPhysicalDeviceMemoryProperties mem;
static VkDevice dev;
static VkDeviceMemory alloc(VkMemoryRequirements r,unsigned flags){
 for(unsigned i=0;i<mem.memoryTypeCount;i++){
  if((r.memoryTypeBits&(1u<<i)) && (mem.memoryTypes[i].propertyFlags&flags)==flags){
   VkDeviceMemory m;
   CHECK(vkAllocateMemory(dev,&(VkMemoryAllocateInfo){.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=r.size,.memoryTypeIndex=i},NULL,&m));return m;
  }
 }
 exit(2);
}
#include "game-vert.h"
#include "game-frag.h"
#define VK(call) do { VkResult result=(call); if(result!=VK_SUCCESS) { \
    fprintf(stderr,"%s failed (%d)\n",#call,result); exit(1); } } while(0)
#define TYPE(x) .sType=VK_STRUCTURE_TYPE_##x
enum { W=64,H=16,BYTES=W*H*4 };
static VkDeviceMemory allocate(VkPhysicalDevice p,VkDevice d,VkMemoryRequirements req,
                               VkMemoryPropertyFlags flags)
{
    VkPhysicalDeviceMemoryProperties mem;
    vkGetPhysicalDeviceMemoryProperties(p,&mem);
    for(uint32_t i=0;i<mem.memoryTypeCount;i++){
        if(!(req.memoryTypeBits&(1u<<i)) || (mem.memoryTypes[i].propertyFlags&flags)!=flags)
            continue;
        VkMemoryAllocateInfo a={TYPE(MEMORY_ALLOCATE_INFO),.allocationSize=req.size,.memoryTypeIndex=i};
        VkDeviceMemory m;
        VK(vkAllocateMemory(d,&a,NULL,&m));
        return m;
    }
    fprintf(stderr,"No compatible memory type\n");
    exit(4);
}

static VkShaderModule module(VkDevice d,const uint32_t *words,size_t size)
{
    VkShaderModuleCreateInfo info={TYPE(SHADER_MODULE_CREATE_INFO),.pCode=words,.codeSize=size};
    VkShaderModule m;
    VK(vkCreateShaderModule(d,&info,NULL,&m));
    return m;
}
int main(void){
 int sock[2];if(socketpair(AF_UNIX,SOCK_DGRAM,0,sock))return 3;
 char fd[32];snprintf(fd,sizeof fd,"%d",sock[1]);setenv("CYAN_SUBMIT_FD",fd,1);
 VkInstance inst;
 CHECK(vkCreateInstance(&(VkInstanceCreateInfo){.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO},NULL,&inst));
 VkPhysicalDevice p;uint32_t count=1;CHECK(vkEnumeratePhysicalDevices(inst,&count,&p));
 VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(p,&props);
 if(count!=1||props.vendorID!=0x1002||props.deviceID!=0x13fe)return 4;
 vkGetPhysicalDeviceMemoryProperties(p,&mem);
 float priority=1;
 VkDeviceQueueCreateInfo qci={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueCount=1,.pQueuePriorities=&priority};
 CHECK(vkCreateDevice(p,&(VkDeviceCreateInfo){.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qci},NULL,&dev));
 VkQueue q;vkGetDeviceQueue(dev,0,0,&q);
 VkCommandPool pool;CHECK(vkCreateCommandPool(dev,&(VkCommandPoolCreateInfo){.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO},NULL,&pool));
 VkCommandBuffer cmd;CHECK(vkAllocateCommandBuffers(dev,&(VkCommandBufferAllocateInfo){.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.commandBufferCount=1},&cmd));
 VkFence f;CHECK(vkCreateFence(dev,&(VkFenceCreateInfo){.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO},NULL,&f));
 VkDevice d=dev;
 FILE *out=fopen("samples.bin","wb");if(!out)return 9;
 int linear=getenv("LINEAR")!=NULL;
 VkSampler sampler;
 VkSamplerCreateInfo si={TYPE(SAMPLER_CREATE_INFO),.magFilter=linear,.minFilter=getenv("MIXED") ? !linear : linear,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_LINEAR,.maxLod=1000};
 CHECK(vkCreateSampler(d,&si,NULL,&sampler));
    VkFormat format=VK_FORMAT_R8G8B8A8_UNORM;
    VkImageCreateInfo ii={TYPE(IMAGE_CREATE_INFO),.imageType=VK_IMAGE_TYPE_2D,.format=format,
        .extent={W,H,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
        .tiling=VK_IMAGE_TILING_OPTIMAL,.usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT};
    VkImage image;
    VK(vkCreateImage(d,&ii,NULL,&image));
    VkMemoryRequirements req;
    vkGetImageMemoryRequirements(d,image,&req);
    VkDeviceMemory im=allocate(p,d,req,0);
    VK(vkBindImageMemory(d,image,im,0));
    VkImageViewCreateInfo vi={TYPE(IMAGE_VIEW_CREATE_INFO),.image=image,.viewType=VK_IMAGE_VIEW_TYPE_2D,
        .format=format,.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
    VkImageView view;
    VK(vkCreateImageView(d,&vi,NULL,&view));
    VkAttachmentDescription color={.format=format,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ar={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ar};
    VkRenderPassCreateInfo ri={TYPE(RENDER_PASS_CREATE_INFO),.attachmentCount=1,.pAttachments=&color,
        .subpassCount=1,.pSubpasses=&sub};
    VkRenderPass rp;
    VK(vkCreateRenderPass(d,&ri,NULL,&rp));
    VkFramebufferCreateInfo fi={TYPE(FRAMEBUFFER_CREATE_INFO),.renderPass=rp,.attachmentCount=1,
        .pAttachments=&view,.width=W,.height=H,.layers=1};
    VkFramebuffer fb;
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    VkShaderModule vs=module(d,vert,sizeof(vert)), fs=module(d,frag,sizeof(frag));
    VkPipelineShaderStageCreateInfo stages[]={
        {TYPE(PIPELINE_SHADER_STAGE_CREATE_INFO),.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=vs,.pName="main"},
        {TYPE(PIPELINE_SHADER_STAGE_CREATE_INFO),.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=fs,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vertices={TYPE(PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO)};
    VkPipelineInputAssemblyStateCreateInfo assembly={TYPE(PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO),
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport vp={0,0,W,H,0,1};
    VkRect2D rect={{0,0},{W,H}};
    VkPipelineViewportStateCreateInfo viewport={TYPE(PIPELINE_VIEWPORT_STATE_CREATE_INFO),
        .viewportCount=1,.pViewports=&vp,.scissorCount=1,.pScissors=&rect};
    VkPipelineRasterizationStateCreateInfo rast={TYPE(PIPELINE_RASTERIZATION_STATE_CREATE_INFO),
        .polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,.lineWidth=1};
    VkPipelineMultisampleStateCreateInfo ms={TYPE(PIPELINE_MULTISAMPLE_STATE_CREATE_INFO),
        .rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState blend={.colorWriteMask=15};
    VkPipelineColorBlendStateCreateInfo blends={TYPE(PIPELINE_COLOR_BLEND_STATE_CREATE_INFO),
        .attachmentCount=1,.pAttachments=&blend};
    VkDescriptorSetLayoutBinding binding={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,
        .descriptorCount=1,.stageFlags=VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo dli={TYPE(DESCRIPTOR_SET_LAYOUT_CREATE_INFO),.bindingCount=1,.pBindings=&binding};
    VkDescriptorSetLayout dl;
    VK(vkCreateDescriptorSetLayout(d,&dli,NULL,&dl));
    VkDescriptorPoolSize size={VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1};
    VkDescriptorPoolCreateInfo dpi={TYPE(DESCRIPTOR_POOL_CREATE_INFO),.maxSets=1,.poolSizeCount=1,.pPoolSizes=&size};
    VkDescriptorPool dp;
    VK(vkCreateDescriptorPool(d,&dpi,NULL,&dp));
    VkDescriptorSetAllocateInfo dai={TYPE(DESCRIPTOR_SET_ALLOCATE_INFO),.descriptorPool=dp,.descriptorSetCount=1,.pSetLayouts=&dl};
    VkDescriptorSet ds;
    VK(vkAllocateDescriptorSets(d,&dai,&ds));
    VkPipelineLayoutCreateInfo li={TYPE(PIPELINE_LAYOUT_CREATE_INFO),.setLayoutCount=1,.pSetLayouts=&dl,.pushConstantRangeCount=1,.pPushConstantRanges=&(VkPushConstantRange){VK_SHADER_STAGE_FRAGMENT_BIT,0,8}};
    VkPipelineLayout layout;
    VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkGraphicsPipelineCreateInfo gi={TYPE(GRAPHICS_PIPELINE_CREATE_INFO),.renderPass=rp,.layout=layout,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vertices,.pInputAssemblyState=&assembly,
        .pViewportState=&viewport,.pRasterizationState=&rast,.pMultisampleState=&ms,.pColorBlendState=&blends};
    VkPipeline pipeline;
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gi,NULL,&pipeline));
 unsigned w,h,n,total=0;
 while(scanf("%u%u%u",&w,&h,&n)==3){
  if(!w||!h||w>2048||h>2048||n<1||n>8)return 5;
  VkBufferImageCopy reg[8]={0};size_t len=0;
  for(unsigned i=0;i<n;i++){
   unsigned x=(w>>i)?w>>i:1,y=(h>>i)?h>>i:1;
   reg[i]=(VkBufferImageCopy){.bufferOffset=len,.imageExtent={x,y,1},.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,i,0,1}};
   len+=x*y*4;
  }
  size_t stride=(len+511)&~255UL;
  VkBuffer b;CHECK(vkCreateBuffer(dev,&(VkBufferCreateInfo){.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=2*stride+BYTES+256,.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT},NULL,&b));
  VkMemoryRequirements r;vkGetBufferMemoryRequirements(dev,b,&r);
  VkDeviceMemory bm=alloc(r,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
  CHECK(vkBindBufferMemory(dev,b,bm,0));void *map;CHECK(vkMapMemory(dev,bm,0,2*stride+BYTES+256,0,&map));
  unsigned char *v=map;memset(v,0x59,2*stride+BYTES+256);
  for(size_t j=0;j<len;j++)v[j]=(j*37+(j>>8)*19+(j>>16)*101+total)&255;
  VkImage im;CHECK(vkCreateImage(dev,&(VkImageCreateInfo){.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,.extent={w,h,1},.mipLevels=n,.arrayLayers=1,.samples=1,.usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT},NULL,&im));
  vkGetImageMemoryRequirements(dev,im,&r);VkDeviceMemory mm=alloc(r,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);CHECK(vkBindImageMemory(dev,im,mm,0));
  VkImageViewCreateInfo mi=vi;mi.image=im;mi.subresourceRange.levelCount=n;
  VkImageView mipview;CHECK(vkCreateImageView(dev,&mi,NULL,&mipview));
  VkDescriptorImageInfo info={sampler,mipview,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
  VkWriteDescriptorSet upd={TYPE(WRITE_DESCRIPTOR_SET),.dstSet=ds,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.pImageInfo=&info};
  vkUpdateDescriptorSets(dev,1,&upd,0,NULL);
  CHECK(vkBeginCommandBuffer(cmd,&(VkCommandBufferBeginInfo){.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO}));
  VkImageMemoryBarrier bar={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=im,.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,n,0,1}};
  vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&bar);
  vkCmdCopyBufferToImage(cmd,b,im,bar.newLayout,n,reg);
  bar.oldLayout=bar.newLayout;bar.newLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;bar.srcAccessMask=bar.dstAccessMask;bar.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
  vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&bar);
  for(unsigned i=0;i<n;i++)reg[i].bufferOffset+=stride;
  vkCmdCopyImageToBuffer(cmd,im,bar.newLayout,b,n,reg);
  bar.oldLayout=bar.newLayout;bar.newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
  bar.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_TRANSFER_READ_BIT;bar.dstAccessMask=VK_ACCESS_SHADER_READ_BIT;
  vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,0,0,NULL,0,NULL,1,&bar);
  VkRenderPassBeginInfo begin={TYPE(RENDER_PASS_BEGIN_INFO),.renderPass=rp,.framebuffer=fb,.renderArea=rect};
  vkCmdBeginRenderPass(cmd,&begin,VK_SUBPASS_CONTENTS_INLINE);
  vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipeline);
  vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,&ds,0,NULL);
  float dims[]={w,h};vkCmdPushConstants(cmd,layout,VK_SHADER_STAGE_FRAGMENT_BIT,0,8,dims);
  vkCmdDraw(cmd,3,1,0,0);vkCmdEndRenderPass(cmd);
  bar.image=image;bar.subresourceRange.levelCount=1;bar.oldLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL;
  bar.newLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;bar.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;bar.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
  vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&bar);
  VkBufferImageCopy copy={.bufferOffset=2*stride,.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent={W,H,1}};
  vkCmdCopyImageToBuffer(cmd,image,bar.newLayout,b,1,&copy);
  VkMemoryBarrier host={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
  vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,NULL,0,NULL);
  CHECK(vkEndCommandBuffer(cmd));
  if(!getenv("STOCK") && send(sock[0],"G",1,0)!=1)return 6;
  CHECK(vkQueueSubmit(q,1,&(VkSubmitInfo){.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd},f));
  CHECK(vkWaitForFences(dev,1,&f,1,3000000000ULL));
  for(size_t j=0;j<stride;j++){
   unsigned expected=j<len?(j*37+(j>>8)*19+(j>>16)*101+total)&255:0x59;
   if(v[j]!=expected||v[j+stride]!=expected){fprintf(stderr,"mismatch %ux%u offset=%zu\n",w,h,j);return 7;}
  }
  if(fwrite(v+2*stride,1,BYTES,out)!=BYTES)return 11;
  for(size_t j=0;j<256;j++)if(v[2*stride+BYTES+j]!=0x59)return 12;
  printf("PASS %u %u %u %zu\n",w,h,n,len);fflush(stdout);total++;
  CHECK(vkResetCommandPool(dev,pool,0));CHECK(vkResetFences(dev,1,&f));
  vkDestroyImageView(dev,mipview,NULL);vkUnmapMemory(dev,bm);vkDestroyImage(dev,im,NULL);vkDestroyBuffer(dev,b,NULL);vkFreeMemory(dev,mm,NULL);vkFreeMemory(dev,bm,NULL);
 }
 fclose(out);vkDestroySampler(dev,sampler,NULL);
    vkDestroyPipeline(d,pipeline,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);
    vkDestroyDescriptorPool(d,dp,NULL);
    vkDestroyDescriptorSetLayout(d,dl,NULL);
    vkDestroyShaderModule(d,vs,NULL);
    vkDestroyShaderModule(d,fs,NULL);
    vkDestroyFramebuffer(d,fb,NULL);
    vkDestroyRenderPass(d,rp,NULL);
    vkDestroyImageView(d,view,NULL);
    vkDestroyImage(d,image,NULL);
    vkFreeMemory(d,im,NULL);
 vkDestroyFence(dev,f,NULL);vkDestroyCommandPool(dev,pool,NULL);vkDestroyDevice(dev,NULL);vkDestroyInstance(inst,NULL);
 return total?0:8;
}
