set -eu
for s in vert frag; do
    glslangValidator -V "cube.$s" -o "cube-$s.spv"
    spirv-val --target-env vulkan1.0 "cube-$s.spv"
    glslangValidator -V "cube.$s" --vn "$s" -o "cube-$s.h"
done
cc -std=gnu11 -O2 -Wall -Wextra -Werror window.c -o window -l:libxcb.so.1 -l:libvulkan.so.1 -lm
