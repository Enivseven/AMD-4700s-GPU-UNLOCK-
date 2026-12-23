#!/usr/bin/env bash
# Read-only BC-250 host snapshot. Writes only the requested local output files.
set -u
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out="${1:-$root/logs/live-bc250-$(date +%F-%H%M%S)}"
mkdir -p "$out"
run() {
  local file="$1"; shift
  { printf '$'; printf ' %q' "$@"; printf '\n'; "$@"; } >"$out/$file" 2>&1 || true
}
{
  date --iso-8601=seconds
  uname -a
  cat /etc/os-release
  printf '\n== PCI devices ==\n'
  lspci -Dnnk
  printf '\n== PCI topology ==\n'
  lspci -Dtvnn
  printf '\n== BC-250 GPU and sibling functions ==\n'
  for bdf in 01:00.0 01:00.1 01:00.2; do lspci -s "$bdf" -vvnnk; done
} >"$out/system-pci.txt" 2>&1 || true
journalctl -k -b --no-pager 2>/dev/null | rg -i 'amdgpu|drm|gfx|smu|psp|vcn|sdma|compute unit|firmware' | sed -E 's/root=UUID=[^ ]+/root=UUID=<redacted>/g' >"$out/kernel-gpu.txt" || true
{
  dev=/sys/class/drm/card0/device
  for f in "$dev"/vendor "$dev"/device "$dev"/subsystem_vendor "$dev"/subsystem_device "$dev"/revision "$dev"/uevent "$dev"/mem_info_vram_total "$dev"/mem_info_vram_used "$dev"/mem_info_vis_vram_total "$dev"/mem_info_vis_vram_used "$dev"/pp_dpm_sclk "$dev"/pp_dpm_mclk "$dev"/gpu_busy_percent "$dev"/mem_busy_percent; do
    [ -r "$f" ] || continue
    echo "== $f =="
    cat "$f" 2>&1 || true
  done
  echo '== GPU sysfs topology/firmware paths =='
  find "$dev" -maxdepth 4 \( -path '*/gpu_info' -o -path '*/firmware*' -o -path '*/ip_discovery*' -o -path '*/hwmon/*' -o -path '*/ras/*' \) -print 2>/dev/null | sort
} >"$out/sysfs-topology-firmware.txt" 2>&1
run amd-smi-list.txt amd-smi list -e -g 0
run amd-smi-static.txt amd-smi static -a -b -I -v -c -B -C ALL -g 0
run amd-smi-firmware.txt amd-smi firmware -f -g 0
run amd-smi-metric.txt amd-smi metric -m -u -p -c -t -P -V -l -g 0
run software-vulkan.txt bash -c 'uname -r; rpm -q mesa-dri-drivers mesa-vulkan-drivers vulkan-loader; modinfo amdgpu | head -35; vulkaninfo --summary'
if [ -r /sys/kernel/debug/dri/0/amdgpu_firmware_info ]; then
  cat /sys/kernel/debug/dri/0/amdgpu_firmware_info >"$out/debugfs-firmware-info.txt" 2>&1 || true
else
  echo 'unavailable: /sys/kernel/debug/dri/0/amdgpu_firmware_info' >"$out/debugfs-firmware-info.txt"
fi
if [ -r /sys/kernel/debug/dri/0/amdgpu_pm_info ]; then
  cat /sys/kernel/debug/dri/0/amdgpu_pm_info >"$out/debugfs-pm-info.txt" 2>&1 || true
else
  echo 'unavailable: /sys/kernel/debug/dri/0/amdgpu_pm_info' >"$out/debugfs-pm-info.txt"
fi
if [ -r /usr/share/vulkan/icd.d/radeon_icd.x86_64.json ]; then
  VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/radeon_icd.x86_64.json vulkaninfo >"$out/vulkan-radv.txt" 2>&1 || true
fi
printf 'Read-only BC-250 snapshot saved to %s\n' "$out"
