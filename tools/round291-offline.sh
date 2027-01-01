#!/bin/sh
# CPU-only regression checks. Requires a C compiler and Vulkan headers.
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed -n '/^+++ b.*native289_wait.h$/,$ { /^+[^+]/s/^+//p; /^+$/s/^+//p; }' round289-wait.patch >"$tmp/native289_wait.h"
# The test provides mock declarations for the two compute122 hooks.
: >"$tmp/compute122.h"
sed -n '/^+static VkResult$/,/^+static const struct vk_device_entrypoint_table/{ /^+static const struct vk_device_entrypoint_table/!s/^+//p; }' round290-radv-wait.patch >"$tmp/body.inc"
for hz in 100 250 300 1000; do
 cc -std=c11 -O2 -Wall -Werror -DHZ="$hz" -I"$tmp" round289-check.c -o "$tmp/k"
 "$tmp/k"
done
cc -O2 -Wall -Werror -I"$tmp" round291-check.c -o "$tmp/v"
"$tmp/v"
