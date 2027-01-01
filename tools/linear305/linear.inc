/* Private Cyan X11 path. Preserve the existing buffer fallback and never
 * override a caller's explicit WSI buffer choice. */
static bool
cyan305_linear(const struct wsi_device *wsi,
               const struct wsi_base_image_params *params,
               const VkSwapchainCreateInfoKHR *ci)
{
   if (!wsi->sw || params->image_type != WSI_IMAGE_TYPE_CPU ||
       (WSI_DEBUG & WSI_DEBUG_BUFFER) ||
       !debug_get_bool_option("RADV_CYAN_LINEAR_PRESENT305", false))
      return false;
   const struct wsi_cpu_image_params *cpu =
      container_of(params, const struct wsi_cpu_image_params, base);
   ICD_FROM_HANDLE(VkIcdSurfaceBase, surface, ci->surface);
   VK_FROM_HANDLE(vk_physical_device, pd, wsi->pdevice);
   if (cpu->alloc_shm || !surface ||
       (surface->platform != VK_ICD_WSI_PLATFORM_XCB &&
        surface->platform != VK_ICD_WSI_PLATFORM_XLIB) ||
       pd->properties.vendorID != 0x1002 ||
       (pd->properties.deviceID != 0x13fd && pd->properties.deviceID != 0x13fe) ||
       ci->flags || ci->imageArrayLayers != 1 ||
       ci->imageSharingMode != VK_SHARING_MODE_EXCLUSIVE ||
       ci->imageFormat != VK_FORMAT_B8G8R8A8_UNORM ||
       !ci->imageExtent.width || !ci->imageExtent.height ||
       ci->imageExtent.width % 64 || !(ci->imageUsage & VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT) ||
       (ci->imageUsage & ~(VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT |
                           VK_IMAGE_USAGE_TRANSFER_SRC_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT)))
      return false;
   const VkPhysicalDeviceImageFormatInfo2 query = {
      .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_IMAGE_FORMAT_INFO_2,
      .format = ci->imageFormat, .type = VK_IMAGE_TYPE_2D,
      .tiling = VK_IMAGE_TILING_LINEAR, .usage = ci->imageUsage,
      .flags = VK_IMAGE_CREATE_ALIAS_BIT,
   };
   VkImageFormatProperties2 props = { .sType = VK_STRUCTURE_TYPE_IMAGE_FORMAT_PROPERTIES_2 };
   if (wsi->GetPhysicalDeviceImageFormatProperties2(wsi->pdevice, &query, &props) != VK_SUCCESS)
      return false;
   const VkImageFormatProperties *limits = &props.imageFormatProperties;
   return ci->imageExtent.width <= limits->maxExtent.width &&
          ci->imageExtent.height <= limits->maxExtent.height &&
          limits->maxArrayLayers && limits->maxMipLevels &&
          (limits->sampleCounts & VK_SAMPLE_COUNT_1_BIT);
}

