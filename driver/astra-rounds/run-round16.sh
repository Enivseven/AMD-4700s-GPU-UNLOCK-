#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ko="$HOME/.cache/4700s-round4.XBDwQHE5/round16.ko"
dev=/sys/bus/pci/devices/0000:01:00.0
fail() { echo "$*" >&2; exit 1; }
boot=$(cat /proc/sys/kernel/random/boot_id)
[[ "$boot" == 6cb9c3ed-4f86-47dd-ab44-2982dca34019 ]] || fail 'Different boot. Check initialization history first.'
[[ $(cat "$dev/vendor") == 0x1002 && $(cat "$dev/device") == 0x13fd && ! -L "$dev/driver" ]] || fail 'Unexpected or bound GPU'
[[ $(modinfo -F vermagic "$ko") == "$(uname -r) "* ]] || fail 'Kernel mismatch'
echo "64e99c9501071b6f8dd54a4a866f094551454973027153670d609f15819ea7ff  $ko" | sha256sum --check -
[[ $(cat /sys/module/amdgpu/initstate) == live && $(cat /sys/module/amdgpu/refcnt) == 0 ]] || fail 'Module not idle'
[[ -d /sys/bus/pci/drivers/amdgpu && -z $(find /sys/bus/pci/drivers/amdgpu -name '????:??:??.?' -print) ]] || fail 'Another GPU is using amdgpu'
out="round16-$(date +%Y%m%d-%H%M%S).log"
sudo -v
cursor=$(sudo journalctl -k -b -n1 --no-pager --show-cursor -o cat | sed -n 's/^-- cursor: //p')
[[ "$cursor" == s=* ]] || fail 'Missing journal cursor'
echo "Saving $PWD/$out"
sudo rmmod amdgpu
rc=0
sudo insmod "$ko" discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 cg_mask=0 pg_mask=0 prime_gl2_mode=1 prime_tcc_trial=0 prime_vm_mode=1 prime_utcl1_pair=0 prime_local_fw=1 || rc=$?
sleep 2
sudo journalctl -k -b --after-cursor="$cursor" --no-pager -o short-monotonic > "$out"
grep -E '4700S (prime: (round=|local |phase=|iu phase=|link phase=|sdp phase=|op=|walker .*GUS_|gfxhub FB)|perf: (alias |cha\[|chc\[|window=|xack=|idle xack|skipped))|probe with driver|gfx ring test|BUG:|Oops:|Timeout waiting' "$out" || true
exit "$rc"
