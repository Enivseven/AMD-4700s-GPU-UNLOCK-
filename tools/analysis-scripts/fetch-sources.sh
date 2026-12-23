#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
for repo in katzzero/bc250-unofficial-community-guide duggasco/bc250-40cu-unlock xrip/amd-apu-CU-unlock GabriWar/bc250-core-cu-unlock RescueMei/BC250-DXE-SMU-Core-Unlock RescueMei/BC250-DXEv3-BIOSMOD Forbidden-Darkness/AMD-BC-250-UEFI-v2.2-Firmware-Menu-Script bc250-collective/amd_smu_reverse_engineering DryhoppedIPA/bc250-gfx1013-fix; do
  name=${repo##*/}
  curl -fLsS --max-time 30 "https://api.github.com/repos/$repo/commits/HEAD" -o "sources/$name.json" || continue
  sha=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha"])' "sources/$name.json")
  curl -fLsS --max-time 60 "https://codeload.github.com/$repo/tar.gz/$sha" -o "sources/$name.tar.gz" || continue
  mkdir -p "sources/$name"
  tar -xzf "sources/$name.tar.gz" --strip-components=1 -C "sources/$name"
done
base=https://raw.githubusercontent.com/torvalds/linux/v6.18/drivers/gpu/drm/amd
for file in amdgpu/amdgpu_drv.c amdgpu/amdgpu_discovery.c amdgpu/gfx_v10_0.c amdgpu/gmc_v10_0.c pm/swsmu/smu11/cyan_skillfish_ppt.c; do
  curl -fLsS --max-time 30 "$base/$file" -o "sources/${file##*/}" || true
done
curl -fLsS --max-time 30 "$base/include/asic_reg/gc/gc_10_1_0_sh_mask.h" -o sources/gc_10_1_0_sh_mask.h || true
curl -fLsS --max-time 30 "$base/include/asic_reg/gc/gc_10_1_0_offset.h" -o sources/gc_10_1_0_offset.h || true
for file in src/amd/common/ac_gpu_info.c src/amd/vulkan/radv_physical_device.c; do
  curl -fLsS --max-time 30 "https://raw.githubusercontent.com/chaotic-cx/mesa-mirror/mesa-25.3.0/$file" -o "sources/${file##*/}" || true
done
