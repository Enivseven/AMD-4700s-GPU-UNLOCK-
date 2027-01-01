#include <vulkan/vulkan.h>
#include <vulkan/vk_icd.h>
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#define WSI_IMAGE_TYPE_CPU 1
#define WSI_DEBUG_BUFFER 1
static unsigned WSI_DEBUG;
static bool enabled=true;
#define debug_get_bool_option(name,d) enabled
#define container_of(p,type,member) ((const type*)(p))
#define ICD_FROM_HANDLE(t,n,h) t *n=(t*)(h)
#define VK_FROM_HANDLE(t,n,h) struct t *n=(struct t*)(h)
struct wsi_device {bool sw;VkPhysicalDevice pdevice;PFN_vkGetPhysicalDeviceImageFormatProperties2 GetPhysicalDeviceImageFormatProperties2;};
struct wsi_base_image_params {unsigned image_type;};
struct wsi_cpu_image_params {struct wsi_base_image_params base;void *alloc_shm;};
struct vk_physical_device {VkPhysicalDeviceProperties properties;};
#include "linear.inc"
static int queries;
static VkResult rc;
static VkResult query(VkPhysicalDevice p,const VkPhysicalDeviceImageFormatInfo2 *i,VkImageFormatProperties2 *o){
 assert(i->tiling==VK_IMAGE_TILING_LINEAR&&i->type==VK_IMAGE_TYPE_2D&&i->flags==VK_IMAGE_CREATE_ALIAS_BIT);
 assert(i->usage==0x12&&i->format==VK_FORMAT_B8G8R8A8_UNORM);queries++;
 o->imageFormatProperties=(VkImageFormatProperties){{512,512,1},1,1,1,1048576};return rc;
}
int main(void){
 struct vk_physical_device pd={.properties={.vendorID=0x1002,.deviceID=0x13fd}};
 struct wsi_device w={true,(VkPhysicalDevice)&pd,query};
 VkIcdSurfaceBase s={VK_ICD_WSI_PLATFORM_XCB};
 struct wsi_cpu_image_params params={{1},NULL};
 VkSwapchainCreateInfoKHR ci={.surface=(VkSurfaceKHR)&s,.imageFormat=VK_FORMAT_B8G8R8A8_UNORM,.imageExtent={192,144},.imageArrayLayers=1,.imageUsage=0x12};
#define TEST() cyan305_linear(&w,&params.base,&ci)
#define REFUSE(field,value) do{__typeof__(field) prev=field;field=value;assert(!TEST());field=prev;}while(0)
 assert(TEST());pd.properties.deviceID=0x13fe;assert(TEST());
 REFUSE(rc,VK_ERROR_FORMAT_NOT_SUPPORTED);REFUSE(ci.imageExtent.width,576);REFUSE(ci.imageExtent.height,513);
 assert(queries==5);
 REFUSE(WSI_DEBUG,1);REFUSE(enabled,false);REFUSE(w.sw,false);REFUSE(params.base.image_type,2);
 REFUSE(params.alloc_shm,&ci);REFUSE(pd.properties.vendorID,123);REFUSE(pd.properties.deviceID,123);
 REFUSE(s.platform,VK_ICD_WSI_PLATFORM_WAYLAND);REFUSE(ci.surface,VK_NULL_HANDLE);REFUSE(ci.flags,1);
 REFUSE(ci.imageArrayLayers,2);REFUSE(ci.imageSharingMode,VK_SHARING_MODE_CONCURRENT);
 REFUSE(ci.imageFormat,VK_FORMAT_R8G8B8A8_UNORM);REFUSE(ci.imageExtent.width,193);
 REFUSE(ci.imageExtent.height,0);REFUSE(ci.imageUsage,2);REFUSE(ci.imageUsage,0x1a);
 assert(queries==5);puts("PASS 22 linear selection cases");
}
