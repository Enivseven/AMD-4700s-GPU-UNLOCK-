#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MODULE="${AMDGPU_MODULE:-$SCRIPT_DIR/amdgpu.ko}"
LOG="${LOG:-$SCRIPT_DIR/last-run.log}"

exec > >(tee -a "$LOG") 2>&1
echo "=== 4700S volatile GPU unlock $(date -Is) ==="
if [ ! -r "$MODULE" ]; then
    echo "NOTE: module not found at $MODULE"
    echo "      Pass AMDGPU_MODULE=/path/to/amdgpu.ko to load a patched driver after SMU wake."
fi

# Refresh sudo credentials interactively (no stored password)
sudo -v

echo "phase=1 runtime_psp_smu_wake_and_credits"
sudo python3 "$SCRIPT_DIR/wake_credits_driver.py"

echo "phase=2 install_driver_firmware_files"
sudo install -D -m 0644 "$SCRIPT_DIR/ip_discovery.bin" /lib/firmware/amdgpu/ip_discovery.bin
sudo install -D -m 0644 "$SCRIPT_DIR/cyan_skillfish_gpu_info.bin" /lib/firmware/amdgpu/cyan_skillfish_gpu_info.bin

if [ -r "$MODULE" ]; then
    echo "phase=3 load_dependencies_then_remove_stock_amdgpu"
    sudo modprobe amdgpu || true
    sudo rmmod amdgpu || true

    echo "phase=4 insert_4700s_direct_firmware_module"
    sudo insmod "$MODULE" \
        discovery=2 dc=0 fw_load_type=0 \
        ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 \
        async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3

    echo "phase=5 result"
    lspci -nnks 0000:01:00.0 || true
    echo "--- dmesg tail ---"
    sudo dmesg | tail -220
else
    echo "phase=3-5 skipped (no AMDGPU_MODULE supplied; SMU wake + firmware install complete)"
fi
echo "complete=yes"
