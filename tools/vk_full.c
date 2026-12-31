/* Offscreen graphics check. Require the first Vulkan device to be the requested
 * hardware. A compute queue alone must never pass this test. */
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "vert.h"
#include "frag.h"
#define VK(call) do { VkResult result=(call); if(result!=VK_SUCCESS) { \
    fprintf(stderr,"%s failed (%d)\n",#call,result); exit(1); } } while(0)
#define TYPE(x) .sType=VK_STRUCTURE_TYPE_##x
enum { SIDE=64, BYTES=SIDE*SIDE*4, PAD=256 };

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

static void submit_wait(VkDevice d,VkQueue queue,VkCommandBuffer cb,const char *label)
{
    VK(vkEndCommandBuffer(cb));
    VkFenceCreateInfo fenceinfo={TYPE(FENCE_CREATE_INFO)};
    VkFence fence;
    VK(vkCreateFence(d,&fenceinfo,NULL,&fence));
    VkSubmitInfo submit={TYPE(SUBMIT_INFO),.commandBufferCount=1,.pCommandBuffers=&cb};
    printf("Submitting %s\n",label);
    VK(vkQueueSubmit(queue,1,&submit,fence));
    VK(vkWaitForFences(d,1,&fence,VK_TRUE,2000000000ull));
    printf("Completed %s\n",label);
    vkDestroyFence(d,fence,NULL);
}

int main(int argc,char **argv)
{
    setbuf(stdout,NULL);
    if(argc!=3)return 2;
    const int update=!strcmp(argv[2],"update"), clear_only=!strcmp(argv[2],"clear");
    const int full=!strcmp(argv[2],"full");
    const int empty=!strcmp(argv[2],"empty"), draw=full || !strcmp(argv[2],"draw");
    if(!(update || clear_only || empty || draw))return 2;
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
    printf("Vulkan first device %04x:%04x %s\n",props.vendorID,props.deviceID,props.deviceName);
    if(props.vendorID!=0x1002 || props.deviceID!=(ref?0x13feu:0x13fdu) ||
       props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU)return 3;
    VkQueueFamilyProperties queues[32];
    n=32;
    vkGetPhysicalDeviceQueueFamilyProperties(p,&n,queues);
    uint32_t q=0;
    for(;q<n;q++)
        if(queues[q].queueCount && (queues[q].queueFlags&VK_QUEUE_GRAPHICS_BIT))break;
    if(q==n){puts("No graphics queue. No commands submitted.");vkDestroyInstance(instance,NULL);return 5;}
    printf("Graphics family %u flags=%#x\n",q,queues[q].queueFlags);
    float priority=.5f;
    VkDeviceQueueCreateInfo qi={TYPE(DEVICE_QUEUE_CREATE_INFO),.queueFamilyIndex=q,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo di={TYPE(DEVICE_CREATE_INFO),.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VkDevice d;
    VK(vkCreateDevice(p,&di,NULL,&d));
    VkQueue queue;
    vkGetDeviceQueue(d,q,0,&queue);
    VkFormat format=VK_FORMAT_R8G8B8A8_UINT;
    VkImageCreateInfo ii={TYPE(IMAGE_CREATE_INFO),.imageType=VK_IMAGE_TYPE_2D,.format=format,
        .extent={SIDE,SIDE,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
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
    VkBufferCreateInfo bi={TYPE(BUFFER_CREATE_INFO),.size=BYTES+2*PAD,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT};
    VkBuffer buf;
    VK(vkCreateBuffer(d,&bi,NULL,&buf));
    vkGetBufferMemoryRequirements(d,buf,&req);
    VkDeviceMemory bm=allocate(p,d,req,VK_MEMORY_PROPERTY_HOST_COHERENT_BIT|VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT);
    VK(vkBindBufferMemory(d,buf,bm,0));
    void *ptr;
    VK(vkMapMemory(d,bm,0,bi.size,0,&ptr));
    memset(ptr,0xa5,bi.size);
    VkAttachmentDescription color={.format=format,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=full?VK_ATTACHMENT_LOAD_OP_DONT_CARE:VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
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
        .pAttachments=&view,.width=SIDE,.height=SIDE,.layers=1};
    VkFramebuffer fb;
    VK(vkCreateFramebuffer(d,&fi,NULL,&fb));
    VkShaderModule vs=module(d,vert,sizeof(vert)), fs=module(d,frag,sizeof(frag));
    VkPipelineShaderStageCreateInfo stages[]={
        {TYPE(PIPELINE_SHADER_STAGE_CREATE_INFO),.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=vs,.pName="main"},
        {TYPE(PIPELINE_SHADER_STAGE_CREATE_INFO),.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=fs,.pName="main"}};
    VkPipelineVertexInputStateCreateInfo vertices={TYPE(PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO)};
    VkPipelineInputAssemblyStateCreateInfo assembly={TYPE(PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO),
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport vp={0,0,SIDE,SIDE,0,1};
    /* Scale the original triangle to (0,0), (192,0), (0,192).
     * The scissor keeps the actual output at 64x64. */
    if(full)vp=(VkViewport){-32,-48,256,384,0,1};
    VkRect2D rect={{0,0},{SIDE,SIDE}};
    VkPipelineViewportStateCreateInfo viewport={TYPE(PIPELINE_VIEWPORT_STATE_CREATE_INFO),
        .viewportCount=1,.pViewports=&vp,.scissorCount=1,.pScissors=&rect};
    VkPipelineRasterizationStateCreateInfo rast={TYPE(PIPELINE_RASTERIZATION_STATE_CREATE_INFO),
        .polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,.lineWidth=1};
    VkPipelineMultisampleStateCreateInfo ms={TYPE(PIPELINE_MULTISAMPLE_STATE_CREATE_INFO),
        .rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState blend={.colorWriteMask=15};
    VkPipelineColorBlendStateCreateInfo blends={TYPE(PIPELINE_COLOR_BLEND_STATE_CREATE_INFO),
        .attachmentCount=1,.pAttachments=&blend};
    VkPipelineLayoutCreateInfo li={TYPE(PIPELINE_LAYOUT_CREATE_INFO)};
    VkPipelineLayout layout;
    VK(vkCreatePipelineLayout(d,&li,NULL,&layout));
    VkGraphicsPipelineCreateInfo gi={TYPE(GRAPHICS_PIPELINE_CREATE_INFO),.renderPass=rp,.layout=layout,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vertices,.pInputAssemblyState=&assembly,
        .pViewportState=&viewport,.pRasterizationState=&rast,.pMultisampleState=&ms,.pColorBlendState=&blends};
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
    const uint32_t marker=0x1910abcd;
    if(update){
        vkCmdUpdateBuffer(cb,buf,PAD,sizeof(marker),&marker);
    }else if(!empty){
        VkClearValue clear={.color.uint32={7,19,31,255}};
        VkRenderPassBeginInfo start={TYPE(RENDER_PASS_BEGIN_INFO),.renderPass=rp,.framebuffer=fb,
            .renderArea=rect,.clearValueCount=1,.pClearValues=&clear};
        vkCmdBeginRenderPass(cb,&start,VK_SUBPASS_CONTENTS_INLINE);
        if(draw){
            vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,pipeline);
            vkCmdDraw(cb,3,1,0,0);
        }
        vkCmdEndRenderPass(cb);
        submit_wait(d,queue,cb,argv[2]);
        VK(vkResetCommandPool(d,pool,0));
        VK(vkBeginCommandBuffer(cb,&begin));
        VkImageMemoryBarrier barrier={TYPE(IMAGE_MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
            .dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT,.oldLayout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL,
            .newLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
            .dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=image,.subresourceRange=vi.subresourceRange};
        vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,
                             0,0,NULL,0,NULL,1,&barrier);
        VkBufferImageCopy copy={.bufferOffset=PAD,.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent=ii.extent};
        vkCmdCopyImageToBuffer(cb,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,buf,1,&copy);
    }
    if(!empty){
        VkMemoryBarrier host={TYPE(MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
        vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,NULL,0,NULL);
    }
    submit_wait(d,queue,cb,(draw||clear_only)?"readback":argv[2]);
    unsigned char *pixels=ptr;
    unsigned covered=0,errors=0;
    for(unsigned i=0;i<PAD;i++)
        if(pixels[i]!=0xa5 || pixels[PAD+BYTES+i]!=0xa5)errors++;
    for(unsigned y=0;y<SIDE;y++)for(unsigned x=0;x<SIDE;x++){
        /* The diagonal misses every pixel center by at least half a unit. */
        if(update || empty){
            uint32_t expected=(update && !x && !y)?marker:0xa5a5a5a5u;
            if(memcmp(pixels+PAD+4*(y*SIDE+x),&expected,4))errors++;
            continue;
        }
        int inside=full || (draw && x>=8 && y>=8 && 2*(2*x+1)+3*(2*y+1)<272);
        unsigned char want[4]={inside?3*x:7,inside?4*y:19,inside?211:31,255};
        if(memcmp(pixels+PAD+4*(y*SIDE+x),want,4))errors++;
        covered+=inside;
    }

    vkDestroyCommandPool(d,pool,NULL);
    vkDestroyPipeline(d,pipeline,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);
    vkDestroyShaderModule(d,vs,NULL);
    vkDestroyShaderModule(d,fs,NULL);
    vkDestroyFramebuffer(d,fb,NULL);
    vkDestroyRenderPass(d,rp,NULL);
    vkUnmapMemory(d,bm);
    vkDestroyBuffer(d,buf,NULL);
    vkFreeMemory(d,bm,NULL);
    vkDestroyImageView(d,view,NULL);
    vkDestroyImage(d,image,NULL);
    vkFreeMemory(d,im,NULL);
    vkDestroyDevice(d,NULL);
    vkDestroyInstance(instance,NULL);
    printf("Checked 4096 pixels and guards, expected triangle pixels=%u errors=%u\n",covered,errors);
    return errors || covered!=(full?4096u:draw?768u:0u);
}
