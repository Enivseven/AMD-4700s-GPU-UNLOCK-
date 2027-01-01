set -eu
for s in vert frag; do
    glslangValidator -V "lane.$s" -o "lane-$s.spv"
    spirv-val --target-env vulkan1.0 "lane-$s.spv"
    glslangValidator -V "lane.$s" --vn "$s" -o "lane-$s.h"
done
cc -std=c11 -O2 -Wall -Wextra -Werror vk_lane_gfx.c -o vk-lane-gfx -l:libvulkan.so.1
