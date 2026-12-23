#!/bin/bash
set -eu
cd "$HOME/4700s-astra-brief"
bank=${1:?bank}
[[ "$bank" == 0 || "$bank" == 1 ]]
ko=$HOME/.cache/4700s-round4.XBDwQHE5/round8.ko
[[ "$(modinfo -F vermagic "$ko")" == "$(uname -r) "* ]]
[[ ! -L /sys/bus/pci/devices/0000:01:00.0/driver ]]
[[ $(cat /sys/module/amdgpu/refcnt) == 0 ]]
[[ -z $(find /sys/bus/pci/drivers/amdgpu -name '????:??:??.?' -print) ]]
out="round8-$(date +%Y%m%d-%H%M%S)-bank$bank.log"
cursor=$(journalctl -k -b -n1 --show-cursor -o cat | tail -1 | sed 's/^-- cursor: //')
[[ "$cursor" == s=* ]]
echo "$out"
sudo -v
sudo rmmod amdgpu
rc=0
sudo insmod "$ko" discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 cg_mask=0 pg_mask=0 prime_gl2a_upper="$bank" || rc=$?
sleep 2
journalctl -k -b --after-cursor="$cursor" -o short-monotonic --no-pager > "$out"
grep -E '4700S perf:|4700S prime: .*primed|probe with driver|BUG:|Oops:|WARNING:|4700S prime: .*STATUS' "$out" || true
exit "$rc"
