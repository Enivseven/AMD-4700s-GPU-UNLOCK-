#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(head -1 round122-state.txt)"
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test "$(cat "$p/device")" = 0x13fd
test "$(cat "$p/power_state")" = D0
test "$(cat /sys/module/amdgpu/parameters/prime_compute_bind)" = Y
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = 7dfb366492b7a4b3f0b567887d05e9590d5ddb44
for target in "$@"; do
    [[ "$target" =~ ^[0-9]+$ ]] && ((target<=40)) || exit 1
    out=round122-target-$target.log
    test ! -e "$out"
    cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
    test -n "$cursor"
    rc=0
    printf '%s\n' "$target" >"$p/compute_test" || rc=$?
    sleep .15
    journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >"$out"
    if test "$rc" != 0; then tail -12 "$out"; exit 1; fi
    python3 -I round122-check.py "$out" "$target"
done
