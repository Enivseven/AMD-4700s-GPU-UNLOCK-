set -eu
for s in vert frag; do
    glslangValidator -V "triangle.$s" -o "$s.spv"
    spirv-val --target-env vulkan1.0 "$s.spv"
    glslangValidator -V "triangle.$s" --vn "$s" -o "$s.h"
done
cc -std=c11 -O2 -Wall -Wextra -Werror vk_triangle.c -o vk-triangle -l:libvulkan.so.1
