#include <math.h>
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "cube-vert.h"
#include "cube-frag.h"
#define VK(call) do { VkResult result=(call); if(result!=VK_SUCCESS) { \
    fprintf(stderr,"%s failed (%d)\n",#call,result); exit(1); } } while(0)
#define TYPE(x) .sType=VK_STRUCTURE_TYPE_##x
enum { W=128,H=96,BYTES=W*H*4,PAD=256,INPUT=BYTES+2*PAD,SCENE=16+256*4 };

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

int main(int argc,char **argv)
{
    setbuf(stdout,NULL);
    if(argc!=2)return 2;
    int ref=!strcmp(argv[1],"bc250");
    if(!ref && strcmp(argv[1],"4700s"))return 2;
    VkInstanceCreateInfo ci={TYPE(INSTANCE_CREATE_INFO)};
    VkInstance instance;
    VK(vkCreateInstance(&ci,NULL,&instance));
    VkPhysicalDevice gpus[16];
    uint32_t n=16;
    VK(vkEnumeratePhysicalDevices(instance,&n,gpus));
    if(!n)return 3;
    VkPhysicalDevice p=gpus[0];
    VkPhysicalDeviceProperties props;
    vkGetPhysicalDeviceProperties(p,&props);
    fprintf(stderr,"Vulkan first device %04x:%04x %s\n",props.vendorID,props.deviceID,props.deviceName);
    if(props.vendorID!=0x1002 || props.deviceID!=(ref?0x13feu:0x13fdu) ||
       props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU)return 3;
    VkQueueFamilyProperties queues[32];
    n=32;
    vkGetPhysicalDeviceQueueFamilyProperties(p,&n,queues);
    uint32_t q=0;
    for(;q<n;q++)
        if(queues[q].queueCount && (queues[q].queueFlags&VK_QUEUE_GRAPHICS_BIT))break;
    if(q==n){fputs("Missing graphics queue\n",stderr);vkDestroyInstance(instance,NULL);return 5;}
    fprintf(stderr,"Graphics family %u flags=%#x\n",q,queues[q].queueFlags);
    float priority=.5f;
    VkDeviceQueueCreateInfo qi={TYPE(DEVICE_QUEUE_CREATE_INFO),.queueFamilyIndex=q,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo di={TYPE(DEVICE_CREATE_INFO),.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VkDevice d;
    VK(vkCreateDevice(p,&di,NULL,&d));
    VkQueue queue;
    vkGetDeviceQueue(d,q,0,&queue);
    VkFormat format=VK_FORMAT_R8G8B8A8_UINT;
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
    VkImageCreateInfo zi=ii;
    zi.format=VK_FORMAT_D32_SFLOAT;
    zi.usage=VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT;
    VkImage depth;
    VK(vkCreateImage(d,&zi,NULL,&depth));
    vkGetImageMemoryRequirements(d,depth,&req);
    VkDeviceMemory zm=allocate(p,d,req,0);
    VK(vkBindImageMemory(d,depth,zm,0));
    VkImageViewCreateInfo zvi=vi;
    zvi.image=depth;
    zvi.format=zi.format;
    zvi.subresourceRange.aspectMask=VK_IMAGE_ASPECT_DEPTH_BIT;
    VkImageView zview;
    VK(vkCreateImageView(d,&zvi,NULL,&zview));
    VkBufferCreateInfo bi={TYPE(BUFFER_CREATE_INFO),.size=INPUT+SCENE,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
    VkBuffer buf;
    VK(vkCreateBuffer(d,&bi,NULL,&buf));
    vkGetBufferMemoryRequirements(d,buf,&req);
    VkDeviceMemory bm=allocate(p,d,req,VK_MEMORY_PROPERTY_HOST_COHERENT_BIT|VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT);
    VK(vkBindBufferMemory(d,buf,bm,0));
    void *ptr;
    VK(vkMapMemory(d,bm,0,bi.size,0,&ptr));
    memset(ptr,0xa5,bi.size);
    VkAttachmentDescription color={.format=format,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference ar={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference zr={1,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    VkAttachmentDescription attachments[]={color,color};
    attachments[1].format=zi.format;
    attachments[1].finalLayout=zr.layout;
    attachments[1].storeOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
    VkImageView views[]={view,zview};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ar,.pDepthStencilAttachment=&zr};
    VkRenderPassCreateInfo ri={TYPE(RENDER_PASS_CREATE_INFO),.attachmentCount=2,.pAttachments=attachments,
        .subpassCount=1,.pSubpasses=&sub};
    VkRenderPass rp;
    VK(vkCreateRenderPass(d,&ri,NULL,&rp));
    VkFramebufferCreateInfo fi={TYPE(FRAMEBUFFER_CREATE_INFO),.renderPass=rp,.attachmentCount=2,
        .pAttachments=views,.width=W,.height=H,.layers=1};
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
    VkDescriptorSetLayoutBinding binding={.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount=1,.stageFlags=VK_SHADER_STAGE_VERTEX_BIT|VK_SHADER_STAGE_FRAGMENT_BIT};
    VkDescriptorSetLayoutCreateInfo dli={TYPE(DESCRIPTOR_SET_LAYOUT_CREATE_INFO),.bindingCount=1,.pBindings=&binding};
    VkDescriptorSetLayout dl;
    VK(vkCreateDescriptorSetLayout(d,&dli,NULL,&dl));
    VkDescriptorPoolSize size={VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};
    VkDescriptorPoolCreateInfo dpi={TYPE(DESCRIPTOR_POOL_CREATE_INFO),.maxSets=1,.poolSizeCount=1,.pPoolSizes=&size};
    VkDescriptorPool dp;
    VK(vkCreateDescriptorPool(d,&dpi,NULL,&dp));
    VkDescriptorSetAllocateInfo dai={TYPE(DESCRIPTOR_SET_ALLOCATE_INFO),.descriptorPool=dp,.descriptorSetCount=1,.pSetLayouts=&dl};
    VkDescriptorSet ds;
    VK(vkAllocateDescriptorSets(d,&dai,&ds));
    VkDescriptorBufferInfo range={buf,INPUT,SCENE};
    VkWriteDescriptorSet write={TYPE(WRITE_DESCRIPTOR_SET),.dstSet=ds,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount=1,.pBufferInfo=&range};
    vkUpdateDescriptorSets(d,1,&write,0,NULL);
    VkPipelineLayoutCreateInfo li={TYPE(PIPELINE_LAYOUT_CREATE_INFO),.setLayoutCount=1,.pSetLayouts=&dl};
    VkPipelineLayout layout;
    VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkPipelineDepthStencilStateCreateInfo zstate={TYPE(PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO),
        .depthTestEnable=VK_TRUE,.depthWriteEnable=VK_TRUE,.depthCompareOp=VK_COMPARE_OP_LESS};
    VkGraphicsPipelineCreateInfo gi={TYPE(GRAPHICS_PIPELINE_CREATE_INFO),.renderPass=rp,.layout=layout,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vertices,.pInputAssemblyState=&assembly,
        .pViewportState=&viewport,.pRasterizationState=&rast,.pMultisampleState=&ms,.pColorBlendState=&blends,.pDepthStencilState=&zstate};
    VkPipeline pipeline;
    VK(vkCreateGraphicsPipelines(d,VK_NULL_HANDLE,1,&gi,NULL,&pipeline));
    VkCommandPoolCreateInfo poolinfo={TYPE(COMMAND_POOL_CREATE_INFO),.queueFamilyIndex=q};
    VkCommandPool pool;
    VK(vkCreateCommandPool(d,&poolinfo,NULL,&pool));
    VkCommandBufferAllocateInfo alloc={TYPE(COMMAND_BUFFER_ALLOCATE_INFO),.commandPool=pool,.commandBufferCount=1};
    VkCommandBuffer cb;
    VK(vkAllocateCommandBuffers(d,&alloc,&cb));
    VkCommandBufferBeginInfo begin={TYPE(COMMAND_BUFFER_BEGIN_INFO)};
    VK(vkBeginCommandBuffer(cb,&begin));
    VkClearValue clear[]={{.color.uint32={10,15,30,255}},{.depthStencil={1.0f,0}}};
    VkRenderPassBeginInfo start={TYPE(RENDER_PASS_BEGIN_INFO),.renderPass=rp,.framebuffer=fb,
        .renderArea=rect,.clearValueCount=2,.pClearValues=clear};
    vkCmdBeginRenderPass(cb,&start,VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,pipeline);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,&ds,0,NULL);
    vkCmdDraw(cb,36,1,0,0);
    vkCmdEndRenderPass(cb);
    VkImageMemoryBarrier barrier={TYPE(IMAGE_MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
        .dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT,.oldLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
        .newLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=image,.subresourceRange=vi.subresourceRange};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,
                         0,0,NULL,0,NULL,1,&barrier);
    VkBufferImageCopy copy={.bufferOffset=PAD,.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent=ii.extent};
    vkCmdCopyImageToBuffer(cb,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,buf,1,&copy);
    VkMemoryBarrier host={TYPE(MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
    vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,NULL,0,NULL);
    VK(vkEndCommandBuffer(cb));
    VkFenceCreateInfo fenceinfo={TYPE(FENCE_CREATE_INFO)};
    VkFence fence;
    VK(vkCreateFence(d,&fenceinfo,NULL,&fence));
    VkSubmitInfo submit={TYPE(SUBMIT_INFO),.commandBufferCount=1,.pCommandBuffers=&cb};
    unsigned char *pixels=ptr;
    unsigned frames=0;
    uint32_t scene[SCENE/4]={0};
    for(unsigned y=0;y<16;y++)for(unsigned x=0;x<16;x++){
        unsigned dx=x%8,dy=y%8;
        scene[4+16*y+x]=(!x || !y || x==15 || y==15)?0:
            ((dx==3 || dx==4) && (dy==3 || dy==4))?255:((x/4+y/4)%2?204:125);
    }
    while(frames<32){
        int cmd=getchar();
        if(cmd==EOF)break;
        if(cmd>=32)return 11;
        // Last two samples repeat poses 0 and 1 with all six faces in reverse order.
        double angle=(cmd%30+0.37)*6.283185307179586/30.0;
        float rot[4]={(float)cos(angle),(float)sin(angle),cmd>=30,0};
        memcpy(scene,rot,sizeof(rot));
        memset(pixels+PAD,0,BYTES);
        memcpy(pixels+INPUT,scene,SCENE);
        if(frames)VK(vkResetFences(d,1,&fence));
        VK(vkQueueSubmit(queue,1,&submit,fence));
        VK(vkWaitForFences(d,1,&fence,VK_TRUE,2000000000ull));
        if(memcmp(pixels+INPUT,scene,SCENE))return 13;
        for(unsigned i=0;i<PAD;i++)
            if(pixels[i]!=0xa5 || pixels[PAD+BYTES+i]!=0xa5)return 14;
        for(unsigned i=3;i<BYTES;i+=4)if(pixels[PAD+i]!=255)return 15;
        if(fwrite(pixels+PAD,1,BYTES,stdout)!=BYTES)return 16;
        frames++;
    }
    fprintf(stderr,"Graphics frames=%u\n",frames);
    vkDestroyFence(d,fence,NULL);
    vkDestroyCommandPool(d,pool,NULL);
    vkDestroyPipeline(d,pipeline,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);
    vkDestroyDescriptorPool(d,dp,NULL);
    vkDestroyDescriptorSetLayout(d,dl,NULL);
    vkDestroyShaderModule(d,vs,NULL);
    vkDestroyShaderModule(d,fs,NULL);
    vkDestroyFramebuffer(d,fb,NULL);
    vkDestroyRenderPass(d,rp,NULL);
    vkUnmapMemory(d,bm);
    vkDestroyBuffer(d,buf,NULL);
    vkFreeMemory(d,bm,NULL);
    vkDestroyImageView(d,zview,NULL);
    vkDestroyImage(d,depth,NULL);
    vkFreeMemory(d,zm,NULL);
    vkDestroyImageView(d,view,NULL);
    vkDestroyImage(d,image,NULL);
    vkFreeMemory(d,im,NULL);
    vkDestroyDevice(d,NULL);
    vkDestroyInstance(instance,NULL);
    return frames?0:17;
}
