set -eu
glslangValidator -V ../digits215/digits.comp -o digits.spv
spirv-val --target-env vulkan1.0 digits.spv
glslangValidator -V ../digits215/digits.comp --vn digits -o digits.h
cc -std=gnu11 -O2 -Wall -Wextra -Werror -ffp-contract=off mlp.c -o mlp -l:libvulkan.so.1 -lm
