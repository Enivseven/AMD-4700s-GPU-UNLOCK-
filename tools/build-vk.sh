set -eu
for shader in steering lane; do
    glslangValidator -V "$shader.comp" -o "$shader.spv"
    spirv-val --target-env vulkan1.0 "$shader.spv"
    glslangValidator -V "$shader.comp" --vn steering -o "$shader.h"
done
cc -O2 -Wall -Wextra -Werror -ffp-contract=off vk_4700s.c -o vk-ai -l:libvulkan.so.1
cc -O2 -Wall -Wextra -Werror -DLANE vk_4700s.c -o vk-lane -l:libvulkan.so.1
