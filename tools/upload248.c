#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if(!(x)){fprintf(stderr,"check failed line %d\n",__LINE__);exit(1);} }while(0)
#define VK(x) CHECK((x)==VK_SUCCESS)
static VkPhysicalDevice gpu;
static VkDevice dev;
static void *alloc(VkMemoryRequirements req,VkDeviceMemory *mem){
 VkPhysicalDeviceMemoryProperties props;
 vkGetPhysicalDeviceMemoryProperties(gpu,&props);
 unsigned want=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
 unsigned i=0;
 for(;i<props.memoryTypeCount;i++)
   if((req.memoryTypeBits&(1u<<i)) && (props.memoryTypes[i].propertyFlags&want)==want) break;
 CHECK(i<props.memoryTypeCount && req.size<=1048576);
 VkMemoryAllocateInfo a={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=i};
 VK(vkAllocateMemory(dev,&a,NULL,mem));
 void *p;
 VK(vkMapMemory(dev,*mem,0,VK_WHOLE_SIZE,0,&p));
 return p;
}
int main(int argc,char **argv){
 setbuf(stdout,NULL);
 CHECK(argc==2 && (!strcmp(argv[1],"bc250")||!strcmp(argv[1],"4700s")));
 VkInstance inst;
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
 VK(vkCreateInstance(&ci,NULL,&inst));
 VkPhysicalDevice list[16];uint32_t count=16;
 VK(vkEnumeratePhysicalDevices(inst,&count,list)); CHECK(count);
 gpu=list[0];VkPhysicalDeviceProperties props;
 vkGetPhysicalDeviceProperties(gpu,&props);
 CHECK(props.vendorID==0x1002 && props.deviceID==(!strcmp(argv[1],"bc250")?0x13feu:0x13fdu));
 printf("GPU %04x\n",props.deviceID);
 VkQueueFamilyProperties qp[16]; count=16;vkGetPhysicalDeviceQueueFamilyProperties(gpu,&count,qp);
 CHECK(count && (qp[0].queueFlags&VK_QUEUE_GRAPHICS_BIT));
 float prio=.5f;
 VkDeviceQueueCreateInfo q={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueCount=1,.pQueuePriorities=&prio};
 VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&q};
 VK(vkCreateDevice(gpu,&dc,NULL,&dev));
 VkQueue queue;vkGetDeviceQueue(dev,0,0,&queue);
 enum {W=140,H=140,P=144,N=4*P*(H+2)};
 VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=N,.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT};
 VkBuffer buf;VK(vkCreateBuffer(dev,&bi,NULL,&buf));
 VkMemoryRequirements req;vkGetBufferMemoryRequirements(dev,buf,&req);
 VkDeviceMemory sm,dm;
 unsigned char *src=alloc(req,&sm);VK(vkBindBufferMemory(dev,buf,sm,0));
 for(unsigned i=0;i<N;i++)src[i]=(i*29+i/11+7)%251;
 VkImageCreateInfo ii={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.format=VK_FORMAT_B8G8R8A8_UNORM,.extent={W+2,H+2,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,.tiling=VK_IMAGE_TILING_LINEAR,.usage=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_SAMPLED_BIT,.initialLayout=VK_IMAGE_LAYOUT_PREINITIALIZED};
 VkImage img;VK(vkCreateImage(dev,&ii,NULL,&img));
 vkGetImageMemoryRequirements(dev,img,&req);
 unsigned char *dst=alloc(req,&dm);VK(vkBindImageMemory(dev,img,dm,0));
 VkImageSubresource sub={VK_IMAGE_ASPECT_COLOR_BIT,0,0};VkSubresourceLayout l;
 vkGetImageSubresourceLayout(dev,img,&sub,&l);
 CHECK(l.offset<=req.size && l.rowPitch>=4*(W+2) && l.rowPitch<=(req.size-l.offset)/(H+2));
 memset(dst,0xa5,req.size);
 VkCommandPoolCreateInfo pc={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
 VkCommandPool pool;VK(vkCreateCommandPool(dev,&pc,NULL,&pool));
 VkCommandBufferAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.commandBufferCount=1};
 VkCommandBuffer cmd;VK(vkAllocateCommandBuffers(dev,&ai,&cmd));
 VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
 VK(vkBeginCommandBuffer(cmd,&begin));
 VkImageMemoryBarrier bar={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_HOST_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.oldLayout=VK_IMAGE_LAYOUT_PREINITIALIZED,.newLayout=VK_IMAGE_LAYOUT_GENERAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=img,.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
 vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&bar);
 VkBufferImageCopy copy={.bufferOffset=4*P,.bufferRowLength=P,.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageOffset={1,1,0},.imageExtent={W,H,1}};
 vkCmdCopyBufferToImage(cmd,buf,img,VK_IMAGE_LAYOUT_GENERAL,1,&copy);
 bar.oldLayout=VK_IMAGE_LAYOUT_GENERAL;bar.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;bar.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
 vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,0,NULL,1,&bar);
 VK(vkEndCommandBuffer(cmd));
 VkFenceCreateInfo fc={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence;
 VK(vkCreateFence(dev,&fc,NULL,&fence));
 VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
 printf("READY %lu\n",(unsigned long)l.rowPitch);CHECK(getchar()=='G');
 VK(vkQueueSubmit(queue,1,&si,fence));
 VK(vkWaitForFences(dev,1,&fence,VK_TRUE,2000000000ull));
 for(unsigned y=0;y<H+2;y++)for(unsigned x=0;x<4*(W+2);x++){
   unsigned char expected=(y>0 && y<=H && x>=4 && x<4*(W+1))?src[y*P*4+x-4]:0xa5;
   CHECK(dst[l.offset+y*l.rowPitch+x]==expected);
 }
 for(unsigned i=0;i<N;i++)CHECK(src[i]==(i*29+i/11+7)%251);
 vkDestroyFence(dev,fence,NULL);vkDestroyCommandPool(dev,pool,NULL);
 vkUnmapMemory(dev,sm);vkUnmapMemory(dev,dm);vkDestroyImage(dev,img,NULL);vkDestroyBuffer(dev,buf,NULL);
 vkFreeMemory(dev,dm,NULL);vkFreeMemory(dev,sm,NULL);vkDestroyDevice(dev,NULL);vkDestroyInstance(inst,NULL);
 puts("PASS 19600 pixels 564 border pixels source intact");
}
