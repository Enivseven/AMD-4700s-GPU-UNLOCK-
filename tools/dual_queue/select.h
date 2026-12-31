static uint32_t compute_family(const VkQueueFamilyProperties *families, uint32_t count, int dedicated)
{
    for(uint32_t i=0;i<count;i++){
        VkQueueFlags flags=families[i].queueFlags;
        if(!families[i].queueCount || !(flags&VK_QUEUE_COMPUTE_BIT))continue;
        if(dedicated && (flags&VK_QUEUE_GRAPHICS_BIT))continue;
        return i;
    }
    return count;
}
