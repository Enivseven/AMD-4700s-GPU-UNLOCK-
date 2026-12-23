#!/usr/bin/env bash
set -euo pipefail
echo 'Retired. Direct cold insertion lacks verified GC readiness. See round11-cold-audit.md.' >&2
exit 2
cd "$(dirname "$0")"
case ${1:-A} in A) mode=1;; B) mode=2;; C) mode=3;; *) echo 'Choose A, B or C' >&2; exit 2;; esac
ko="$HOME/.cache/4700s-round4.XBDwQHE5/round11-cold.ko"
dev=/sys/bus/pci/devices/0000:01:00.0
fail() { echo "$*" >&2; exit 1; }
[[ $(cat "$dev/vendor") == 0x1002 && $(cat "$dev/device") == 0x13fd ]] || fail 'Unexpected device'
[[ ! -L "$dev/driver" ]] || fail 'GPU already bound'
[[ $(modinfo -F vermagic "$ko") == "$(uname -r) "* ]] || fail 'Kernel mismatch'
echo "f77ceabfaee4cca7c28281b4ca2ac502439b39e40e2aa546699af0d3f12a7a72  $ko" | sha256sum --check -
boot=$(cat /proc/sys/kernel/random/boot_id)
out="round11-$boot-${1:-A}.log"
sudo -v
sudo journalctl -k -b -o short-monotonic --no-pager > "$out.before"
# A boot-time discovery failure exits ip_early_init before GMC sw_init.
# Accept only the observed single failed probe, or no probe at all.
check_prior_probe() {
    awk '
    /4700S (prime|perf|UMA check):/ { bad=1 }
    /amdgpu 0000:01:00[.]0:/ {
        sub(/^.*amdgpu 0000:01:00[.]0: /, "")
        if (++n == 1 && /^enabling device /) next
        if (n == 2 && /^amdgpu: initializing kernel modesetting .*0x1002:0x13FD /) next
        if (n == 3 && /^amdgpu: register mmio base: /) next
        if (n == 4 && /^amdgpu: register mmio size: /) next
        if (n == 5 && /^amdgpu: get invalid ip discovery binary signature$/) next
        if (n == 6 && /discovery failed: -22$/) next
        if (n == 7 && /^amdgpu: Fatal error during GPU init$/) next
        if (n == 8 && /^probe with driver amdgpu failed with error -22$/) next
        bad=1
    }
    END {
        if (bad || (n && n != 8)) exit 1
        if (n == 8) print "Boot probe stopped at IP discovery (-22), before GMC. Proceeding with first GMC attempt."
    }' "$1"
}
check_prior_probe "$out.before" || fail 'Prior or incomplete initialization detected. Check the saved boot log.'
if [[ -d /sys/module/amdgpu ]]; then
    [[ $(cat /sys/module/amdgpu/refcnt) == 0 && -d /sys/bus/pci/drivers/amdgpu ]] || fail 'amdgpu busy or driver state unknown'
    [[ -z $(find /sys/bus/pci/drivers/amdgpu -name '????:??:??.?' -print) ]] || fail 'amdgpu has a bound device'
    sudo rmmod amdgpu
fi
deps=$(modinfo -F depends "$ko")
for dep in ${deps//,/ }; do
    sudo modprobe "$dep"
done
[[ ! -L "$dev/driver" && ! -d /sys/module/amdgpu ]] || fail 'GPU or driver state changed'
echo "Saving kernel log to $out"
rc=0
sudo insmod "$ko" discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 cg_mask=0 pg_mask=0 prime_gl2a_upper=0 prime_tcc_trial=0 prime_gl2_mode=1 prime_vm_mode="$mode" || rc=$?
sleep 2
sudo journalctl -k -b -o short-monotonic --no-pager > "$out"
grep -Ei '4700S (prime|perf):|Timeout waiting for .*flush|probe with driver|BUG:|Oops:|WARNING:' "$out" || true
exit "$rc"
