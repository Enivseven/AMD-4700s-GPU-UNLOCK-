set -eu
for s in vert frag; do
    glslangValidator -V "cube.$s" -o "cube-$s.spv"
    spirv-val --target-env vulkan1.0 "cube-$s.spv"
    glslangValidator -V "cube.$s" --vn "$s" -o "cube-$s.h"
done
cc -std=c11 -O2 -Wall -Wextra -Werror vk_cube_gfx.c -o vk-cube-gfx -l:libvulkan.so.1 -lm
