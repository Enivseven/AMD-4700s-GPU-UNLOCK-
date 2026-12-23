#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ko="$HOME/.cache/4700s-round4.XBDwQHE5/round23.ko"
dev=/sys/bus/pci/devices/0000:01:00.0
fail() { echo "$*" >&2; exit 1; }
[[ $# == 1 && ( $1 == --observe || $1 == --check ) ]] || fail 'Explicit --observe required. Experimental GPU initialization can hang the machine. Save work first.'
boot=$(cat /proc/sys/kernel/random/boot_id)
[[ "$boot" == 6cb9c3ed-4f86-47dd-ab44-2982dca34019 ]] || fail 'Different boot. Check initialization history first.'
[[ $(cat "$dev/vendor") == 0x1002 && $(cat "$dev/device") == 0x13fd && ! -L "$dev/driver" ]] || fail 'Unexpected or bound GPU'
[[ $(modinfo -F vermagic "$ko") == "$(uname -r) "* ]] || fail 'Kernel mismatch'
echo "28c9a083ae451402ed7a4df0f02bef4903526c6c8638002631ba5ab7b96c46a0  $ko" | sha256sum --check -
[[ $(cat /sys/module/amdgpu/initstate) == live && $(cat /sys/module/amdgpu/refcnt) == 0 ]] || fail 'Module not idle'
[[ -d /sys/bus/pci/drivers/amdgpu && -z $(find /sys/bus/pci/drivers/amdgpu -name '????:??:??.?' -print) ]] || fail 'Another GPU is using amdgpu'
marker=".round23-$boot.started"
[[ ! -e "$marker" ]] || fail 'Round 23 already started. Inspect the saved capture.'
if [[ $1 == --check ]]; then
    echo 'Local preflight passed. No hardware changes. Journal history will be checked again at trial time.'
    exit 0
fi
out="round23-$(date +%Y%m%d-%H%M%S).log"
sudo -v
cursor=$(sudo journalctl -k -b -n1 --no-pager --show-cursor -o cat | sed -n 's/^-- cursor: //p')
[[ "$cursor" == s=* ]] || fail 'Missing journal cursor'
echo "Saving $PWD/$out"
history=$(sudo journalctl -k -b -o cat --no-pager) || fail 'Cannot verify journal history'
grep -Fq '4700S prime: GUS result en=0x1 credits=0x3f3fff err=0x300 status3=0x10000000 polls=100' <<<"$history" || fail 'Missing round 17 readback'
grep -Fq '4700S prime: round=22 probe=1' <<<"$history" || fail 'Missing round 22 probe'
if grep -Eq '4700S prime: round=23 ' <<<"$history"; then
    fail 'Round 23 already attempted on this boot. Inspect the log before any further trial.'
fi
unset history
( set -C; printf '%s\n' "$out" > "$marker" ) || fail 'Could not reserve a single attempt'
sync "$marker"
sudo rmmod amdgpu
rc=0
sudo insmod "$ko" discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 cg_mask=0 pg_mask=0 prime_gl2_mode=1 prime_gl2a_upper=0 prime_tcc_trial=0 prime_vm_mode=1 prime_utcl1_pair=0 prime_local_fw=1 prime_gus_observe=1 || rc=$?
sleep 2
sudo journalctl -k -b --after-cursor="$cursor" --no-pager -o short-monotonic > "$out"
grep -E '4700S (prime: (round=|GUS |local |phase=|iu phase=|link phase=|sdp phase=|op=|walker .*(GUS_|GCEA_MISC)|gfxhub FB)|perf: (alias |cha\[|chc\[|window=|check gl2|gl2c|gl2a|late gl2a|route |skipped))|probe with driver|gfx ring test|BUG:|Oops:|Timeout waiting' "$out" || true
if grep -Eq 'BUG:|Oops:|kernel panic' "$out"; then
    echo 'Kernel failure. Stop and inspect the capture.'
    exit 1
elif grep -Eq 'GUS observe stopped|GUS observe rejected' "$out"; then
    echo 'Stopped before PRIME. Inspect GUS readback before any further changes.'
    exit 1
elif grep -Fq 'primed=0' "$out"; then
    echo 'PRIME timed out. Module insertion alone does not establish probe success.'
    exit 1
elif ! grep -Fq '4700S prime: GUS observe stable' "$out" || ! grep -Fq 'primed=1' "$out" || [[ ! -L "$dev/driver" ]]; then
    echo 'No confirmed successful PRIME and driver binding. Inspect the capture.'
    exit 1
fi
echo 'PRIME completed and device bound. Ring and shader execution need independent verification.'
exit "$rc"
