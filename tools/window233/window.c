#define VK_USE_PLATFORM_XCB_KHR
#include <xcb/xcb.h>
#include <unistd.h>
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
    setbuf(stdout,NULL); setbuf(stderr,NULL);
    if(argc!=2)return 2;
    int ref=!strcmp(argv[1],"bc250");
    if(!ref && strcmp(argv[1],"4700s"))return 2;
    const char *ext[]={"VK_KHR_surface","VK_KHR_xcb_surface"};
    VkInstanceCreateInfo ci={TYPE(INSTANCE_CREATE_INFO),.enabledExtensionCount=2,.ppEnabledExtensionNames=ext};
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
    fprintf(stderr,"cache-id ");
    for(unsigned nbyte=0;nbyte<VK_UUID_SIZE;nbyte++) fprintf(stderr,"%02x",props.pipelineCacheUUID[nbyte]);
    fprintf(stderr,"\n");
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
    int screen_no=0;
    xcb_connection_t *x=xcb_connect(NULL,&screen_no);
    if(!x || xcb_connection_has_error(x) || screen_no!=0)return 21;
    xcb_screen_t *screen=xcb_setup_roots_iterator(xcb_get_setup(x)).data;
    if(!screen || screen->root_depth!=24)return 22;
    xcb_window_t win=xcb_generate_id(x);
    xcb_create_window(x,24,win,screen->root,0,0,W,H,0,XCB_WINDOW_CLASS_INPUT_OUTPUT,
                      screen->root_visual,0,NULL);
    xcb_map_window(x,win);
    if(xcb_flush(x)<=0)return 23;
    VkXcbSurfaceCreateInfoKHR surface_info={TYPE(XCB_SURFACE_CREATE_INFO_KHR),.connection=x,.window=win};
    VkSurfaceKHR surface;
    VK(vkCreateXcbSurfaceKHR(instance,&surface_info,NULL,&surface));
    VkBool32 supported;
    VK(vkGetPhysicalDeviceSurfaceSupportKHR(p,q,surface,&supported));
    if(!supported)return 24;
    VkSurfaceCapabilitiesKHR caps;
    VK(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(p,surface,&caps));
    if(caps.currentExtent.width!=W || caps.currentExtent.height!=H ||
       !(caps.supportedUsageFlags&VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT) ||
       !(caps.supportedCompositeAlpha&VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR))return 25;
    VkSurfaceFormatKHR formats[64]; n=64;
    VK(vkGetPhysicalDeviceSurfaceFormatsKHR(p,surface,&n,formats));
    VkFormat format=VK_FORMAT_B8G8R8A8_UNORM;
    unsigned f=0;
    while(f<n && (formats[f].format!=format || formats[f].colorSpace!=VK_COLOR_SPACE_SRGB_NONLINEAR_KHR))f++;
    if(f==n)return 26;
    const char *devext[]={"VK_KHR_swapchain"};
    VkDeviceCreateInfo di={TYPE(DEVICE_CREATE_INFO),.enabledExtensionCount=1,.ppEnabledExtensionNames=devext,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VkDevice d;
    VK(vkCreateDevice(p,&di,NULL,&d));
    VkQueue queue;
    vkGetDeviceQueue(d,q,0,&queue);
    VkSwapchainCreateInfoKHR sc={TYPE(SWAPCHAIN_CREATE_INFO_KHR),.surface=surface,
        .minImageCount=caps.minImageCount,.imageFormat=format,.imageColorSpace=formats[f].colorSpace,
        .imageExtent={W,H},.imageArrayLayers=1,.imageUsage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT,
        .imageSharingMode=VK_SHARING_MODE_EXCLUSIVE,.preTransform=caps.currentTransform,
        .compositeAlpha=VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,.presentMode=VK_PRESENT_MODE_FIFO_KHR,.clipped=VK_TRUE};
    VkSwapchainKHR chain;
    VK(vkCreateSwapchainKHR(d,&sc,NULL,&chain));
    VkImage images[16]; uint32_t count=16;
    VK(vkGetSwapchainImagesKHR(d,chain,&count,images));
    fprintf(stderr,"swapchain %ux%u images=%u\n",W,H,count);
    VkMemoryRequirements req;
    VkImageCreateInfo ii={TYPE(IMAGE_CREATE_INFO),.imageType=VK_IMAGE_TYPE_2D,.format=format,
        .extent={W,H,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
        .tiling=VK_IMAGE_TILING_OPTIMAL};
    VkImageViewCreateInfo vi={TYPE(IMAGE_VIEW_CREATE_INFO),.viewType=VK_IMAGE_VIEW_TYPE_2D,
        .format=format,.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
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
    VkBufferCreateInfo bi={TYPE(BUFFER_CREATE_INFO),.size=INPUT+SCENE,.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_STORAGE_BUFFER_BIT};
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
        .initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_PRESENT_SRC_KHR};
    VkAttachmentReference ar={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkAttachmentReference zr={1,VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    VkAttachmentDescription attachments[]={color,color};
    attachments[1].format=zi.format;
    attachments[1].finalLayout=zr.layout;
    attachments[1].storeOp=VK_ATTACHMENT_STORE_OP_DONT_CARE;
    VkImageView views[]={VK_NULL_HANDLE,zview},view[16];
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ar,.pDepthStencilAttachment=&zr};
    VkRenderPassCreateInfo ri={TYPE(RENDER_PASS_CREATE_INFO),.attachmentCount=2,.pAttachments=attachments,
        .subpassCount=1,.pSubpasses=&sub};
    VkRenderPass rp;
    VK(vkCreateRenderPass(d,&ri,NULL,&rp));
    VkFramebufferCreateInfo fi={TYPE(FRAMEBUFFER_CREATE_INFO),.renderPass=rp,.attachmentCount=2,
        .pAttachments=views,.width=W,.height=H,.layers=1};
    VkFramebuffer fb[16];
    VkSemaphore done[16];
    VkSemaphoreCreateInfo si={TYPE(SEMAPHORE_CREATE_INFO)};
    for(unsigned i=0;i<count;i++){
        vi.image=images[i];
        VK(vkCreateImageView(d,&vi,NULL,&view[i]));
        views[0]=view[i];
        VK(vkCreateFramebuffer(d,&fi,NULL,&fb[i]));
        VK(vkCreateSemaphore(d,&si,NULL,&done[i]));
    }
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
    VkImageCreateInfo ti=ii;
    ti.format=VK_FORMAT_R8G8B8A8_UNORM;
    ti.extent=(VkExtent3D){13,11,1};
    VkFormatProperties fp;
    vkGetPhysicalDeviceFormatProperties(p,ti.format,&fp);
    if(!(fp.linearTilingFeatures&VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT))return 40;
    ti.tiling=VK_IMAGE_TILING_LINEAR;
    ti.initialLayout=VK_IMAGE_LAYOUT_PREINITIALIZED;
    ti.usage=VK_IMAGE_USAGE_SAMPLED_BIT;
    VkImage texture;
    VK(vkCreateImage(d,&ti,NULL,&texture));
    vkGetImageMemoryRequirements(d,texture,&req);
    VkDeviceMemory tm=allocate(p,d,req,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    VK(vkBindImageMemory(d,texture,tm,0));
    uint32_t scene[SCENE/4]={0};
    for(unsigned y=0;y<11;y++)for(unsigned x=0;x<13;x++)
        scene[4+13*y+x]=((x*19+y*13)&255) | (((x*23+17)&255)<<8) |
                         (((y*21+31)&255)<<16) | (((x*11u+y*47u+65u)&255u)<<24);
    VkImageSubresource sr={VK_IMAGE_ASPECT_COLOR_BIT,0,0};
    VkSubresourceLayout sublayout;
    vkGetImageSubresourceLayout(d,texture,&sr,&sublayout);
    if(sublayout.rowPitch!=256 || sublayout.offset>req.size ||
       req.size-sublayout.offset<10*sublayout.rowPitch+52)return 41;
    void *host;
    VK(vkMapMemory(d,tm,0,VK_WHOLE_SIZE,0,&host));
    for(unsigned y=0;y<11;y++)
        memcpy((unsigned char *)host+sublayout.offset+y*sublayout.rowPitch,scene+4+13*y,52);
    vkUnmapMemory(d,tm);
    fprintf(stderr,"CPU filled linear RGBA8 13x11 pitch=256\n");
    VkImageViewCreateInfo tvi=vi;
    tvi.image=texture;
    tvi.format=ti.format;
    VkImageView tv;
    VK(vkCreateImageView(d,&tvi,NULL,&tv));
    VkSamplerCreateInfo sci={TYPE(SAMPLER_CREATE_INFO),.magFilter=VK_FILTER_NEAREST,
        .minFilter=VK_FILTER_NEAREST,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,
        .addressModeU=VK_SAMPLER_ADDRESS_MODE_REPEAT,
        .addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,
        .addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    if(getenv("TEST_CLAMP")) sci.addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE;
    if(getenv("TEST_REPEAT")) sci.addressModeV=VK_SAMPLER_ADDRESS_MODE_REPEAT;
    if(getenv("TEST_LINEAR")) sci.minFilter=sci.magFilter=VK_FILTER_LINEAR;
    VkSampler sampler;
    VK(vkCreateSampler(d,&sci,NULL,&sampler));
    VkDescriptorSetLayoutBinding bindings[]={
        {.binding=0,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_VERTEX_BIT},
        {.binding=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.stageFlags=VK_SHADER_STAGE_FRAGMENT_BIT}};
    VkDescriptorSetLayoutCreateInfo dli={TYPE(DESCRIPTOR_SET_LAYOUT_CREATE_INFO),.bindingCount=2,.pBindings=bindings};
    VkDescriptorSetLayout dl;
    VK(vkCreateDescriptorSetLayout(d,&dli,NULL,&dl));
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1},{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1}};
    VkDescriptorPoolCreateInfo dpi={TYPE(DESCRIPTOR_POOL_CREATE_INFO),.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    VkDescriptorPool dp;
    VK(vkCreateDescriptorPool(d,&dpi,NULL,&dp));
    VkDescriptorSetAllocateInfo dai={TYPE(DESCRIPTOR_SET_ALLOCATE_INFO),.descriptorPool=dp,.descriptorSetCount=1,.pSetLayouts=&dl};
    VkDescriptorSet ds;
    VK(vkAllocateDescriptorSets(d,&dai,&ds));
    VkDescriptorBufferInfo range={buf,INPUT,SCENE};
    VkWriteDescriptorSet write={TYPE(WRITE_DESCRIPTOR_SET),.dstSet=ds,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,
        .descriptorCount=1,.pBufferInfo=&range};
    vkUpdateDescriptorSets(d,1,&write,0,NULL);
    VkDescriptorImageInfo sampled={sampler,tv,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkWriteDescriptorSet tw={TYPE(WRITE_DESCRIPTOR_SET),.dstSet=ds,.dstBinding=1,
        .descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.descriptorCount=1,.pImageInfo=&sampled};
    vkUpdateDescriptorSets(d,1,&tw,0,NULL);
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
    fprintf(stderr,"PIPELINE_READY\n");
    if(getchar()!='G')return 42;
    VkCommandPoolCreateInfo poolinfo={TYPE(COMMAND_POOL_CREATE_INFO),.queueFamilyIndex=q};
    VkCommandPool pool;
    VK(vkCreateCommandPool(d,&poolinfo,NULL,&pool));
    VkCommandBufferAllocateInfo alloc={TYPE(COMMAND_BUFFER_ALLOCATE_INFO),.commandPool=pool,.commandBufferCount=2*count};
    VkCommandBuffer commands[32];
    VK(vkAllocateCommandBuffers(d,&alloc,commands));
    for(unsigned i=0;i<2*count;i++){
    VkCommandBuffer cb=commands[i];
    VkCommandBufferBeginInfo begin={TYPE(COMMAND_BUFFER_BEGIN_INFO)};
    VK(vkBeginCommandBuffer(cb,&begin));
    VkImageMemoryBarrier barrier={TYPE(IMAGE_MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT,
        .dstAccessMask=VK_ACCESS_SHADER_READ_BIT,.oldLayout=VK_IMAGE_LAYOUT_PREINITIALIZED,
        .newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=texture,.subresourceRange=tvi.subresourceRange};
    if(i<count)vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,0,
        0,NULL,0,NULL,1,&barrier);
    VkClearValue clear[]={{.color.float32={10.f/255,15.f/255,30.f/255,1}},{.depthStencil={1.0f,0}}};
    VkRenderPassBeginInfo start={TYPE(RENDER_PASS_BEGIN_INFO),.renderPass=rp,.framebuffer=fb[i%count],
        .renderArea=rect,.clearValueCount=2,.pClearValues=clear};
    vkCmdBeginRenderPass(cb,&start,VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,pipeline);
    vkCmdBindDescriptorSets(cb,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,0,1,&ds,0,NULL);
    vkCmdDraw(cb,36,1,0,0);
    vkCmdEndRenderPass(cb);
    VK(vkEndCommandBuffer(cb));
    }
    VkFenceCreateInfo fenceinfo={TYPE(FENCE_CREATE_INFO)};
    VkFence fence;
    VK(vkCreateFence(d,&fenceinfo,NULL,&fence));
    VkFence acquire;
    VK(vkCreateFence(d,&fenceinfo,NULL,&acquire));
    VkSubmitInfo submit={TYPE(SUBMIT_INFO),.commandBufferCount=1,.signalSemaphoreCount=1};
    unsigned char *pixels=ptr;
    unsigned frames=0;
    while(frames<8){
        int cmd=getchar();
        if(cmd==EOF)break;
        if(cmd>=32)return 11;
        // Last two samples use angle codes 0 and 1 with all six faces in reverse order.
        double angle=(cmd%30+0.37)*6.283185307179586/30.0;
        float rot[4]={(float)cos(angle),(float)sin(angle),cmd>=30,0};
        memcpy(scene,rot,sizeof(rot));
        memset(pixels+PAD,0,BYTES);
        memcpy(pixels+INPUT,scene,SCENE);
        uint32_t idx;
        if(frames){
            VK(vkResetFences(d,1,&fence));
            VK(vkResetFences(d,1,&acquire));
        }
        VK(vkAcquireNextImageKHR(d,chain,2000000000ull,VK_NULL_HANDLE,acquire,&idx));
        VK(vkWaitForFences(d,1,&acquire,VK_TRUE,2000000000ull));
        fprintf(stderr,"frame=%u image=%u acquired\n",frames,idx);
        submit.pCommandBuffers=&commands[idx+(frames?count:0)];
        submit.pSignalSemaphores=&done[idx];
        VK(vkQueueSubmit(queue,1,&submit,fence));
        VK(vkWaitForFences(d,1,&fence,VK_TRUE,2000000000ull));
        if(memcmp(pixels+INPUT,scene,SCENE))return 13;
        for(unsigned i=0;i<PAD;i++)
            if(pixels[i]!=0xa5 || pixels[PAD+BYTES+i]!=0xa5)return 14;
        VkPresentInfoKHR present={TYPE(PRESENT_INFO_KHR),.waitSemaphoreCount=1,
            .pWaitSemaphores=&done[idx],.swapchainCount=1,.pSwapchains=&chain,.pImageIndices=&idx};
        fprintf(stderr,"frame=%u draw complete\n",frames);
        VK(vkQueuePresentKHR(queue,&present));
        fprintf(stderr,"frame=%u present complete\n",frames);
        usleep(175000);
        xcb_get_image_reply_t *r=xcb_get_image_reply(x,xcb_get_image(x,XCB_IMAGE_FORMAT_Z_PIXMAP,
            win,0,0,W,H,~0u),NULL);
        if(!r || r->depth!=24 || xcb_get_image_data_length(r)!=BYTES)return 27;
        const unsigned char *raw=xcb_get_image_data(r);
        for(unsigned i=0;i<BYTES;i+=4){
            pixels[PAD+i]=raw[i+2]; pixels[PAD+i+1]=raw[i+1];
            pixels[PAD+i+2]=raw[i]; pixels[PAD+i+3]=255;
        }
        free(r);
        if(fwrite(pixels+PAD,1,BYTES,stdout)!=BYTES)return 16;
        frames++;
    }
    fprintf(stderr,"Graphics frames=%u\n",frames);
    VK(vkDeviceWaitIdle(d));
    vkDestroyFence(d,acquire,NULL);
    vkDestroyFence(d,fence,NULL);
    vkDestroyCommandPool(d,pool,NULL);
    vkDestroyPipeline(d,pipeline,NULL);
    vkDestroyPipelineLayout(d,layout,NULL);
    vkDestroyDescriptorPool(d,dp,NULL);
    vkDestroyDescriptorSetLayout(d,dl,NULL);
    vkDestroySampler(d,sampler,NULL);
    vkDestroyImageView(d,tv,NULL);
    vkDestroyImage(d,texture,NULL);
    vkFreeMemory(d,tm,NULL);
    vkDestroyShaderModule(d,vs,NULL);
    vkDestroyShaderModule(d,fs,NULL);
    for(unsigned i=0;i<count;i++){
        vkDestroySemaphore(d,done[i],NULL);
        vkDestroyFramebuffer(d,fb[i],NULL);
        vkDestroyImageView(d,view[i],NULL);
    }
    vkDestroyRenderPass(d,rp,NULL);
    vkUnmapMemory(d,bm);
    vkDestroyBuffer(d,buf,NULL);
    vkFreeMemory(d,bm,NULL);
    vkDestroyImageView(d,zview,NULL);
    vkDestroyImage(d,depth,NULL);
    vkFreeMemory(d,zm,NULL);
    vkDestroySwapchainKHR(d,chain,NULL);
    vkDestroyDevice(d,NULL);
    vkDestroySurfaceKHR(instance,surface,NULL);
    xcb_destroy_window(x,win);
    xcb_disconnect(x);
    vkDestroyInstance(instance,NULL);
    return frames?0:17;
}
