#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(head -1 round123-state.txt)"
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test "$(cat "$p/device")" = 0x13fd
test "$(cat "$p/power_state")" = D0
test "$(cat /sys/module/amdgpu/parameters/prime_compute_bind)" = Y
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = 24e44816295abc8b7a29b684d530f7af443f82f1
test "$(cat /sys/module/amdgpu/parameters/prime_wide_mqd)" = Y
test "$(cat /proc/sys/kernel/random/boot_id)" != c974b45f-abf2-4ee6-bd62-43a827a3f70a
python3 -I round123-check.py round123-run.log
for target in "$@"; do
    [[ "$target" =~ ^[0-9]+$ ]] && ((target<=40)) || exit 1
    out=round123-target-$target.log
    test ! -e "$out"
    cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
    test -n "$cursor"
    rc=0
    printf '%s\n' "$target" >"$p/compute_test" || rc=$?
    sleep .15
    journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >"$out"
    if test "$rc" != 0; then tail -12 "$out"; exit 1; fi
    python3 -I round123-check.py "$out" "$target"
done
