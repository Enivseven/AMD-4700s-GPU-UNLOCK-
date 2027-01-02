set -eu
d=$(mktemp -d)
cd "$d"
trap 'rm -rf "$d"' EXIT
tar -xf -
ulimit -c 0
exec 2>&1
test "$(cat /sys/bus/pci/devices/0000:01:00.0/device)" = 0x13fe
sed -i "s|/home/[^\"]*/libvulkan_radeon.so|$PWD/libvulkan_radeon.so|" 4700s.json
export VK_DRIVER_FILES=$PWD/4700s.json VK_ICD_FILENAMES=$PWD/4700s.json AMD_CU_MASK=0xf RADV_CYAN_LINEAR227=true RADV_CYAN_MIPS285=true
export MESA_SHADER_CACHE_DISABLE=true RADV_LAB241_BOUND=true
export RADV_CYAN_NO_LATE254=true RADV_CYAN_SEPARATE_PS351=true BC_REFERENCE=1
for filter in point linear minlinear maglinear; do
 unset MIXED LINEAR
 case "$filter" in linear|maglinear) export LINEAR=1;; esac
 case "$filter" in minlinear|maglinear) export MIXED=1;; esac
 for driver in stock control test;do
  echo "BEGIN $filter $driver"
  if test "$driver" = stock;then
   icd=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json
   STOCK=1 VK_DRIVER_FILES=$icd VK_ICD_FILENAMES=$icd timeout -k 2 45 ./test <unique
  else
   export RADV_CYAN_MIXED358=false
   if test "$driver" = test; then export RADV_CYAN_MIXED358=true; fi
   timeout -k 2 45 ./test <unique
  fi
  echo "DATA $filter $driver $(base64 -w0 samples.bin)"
 done
done
