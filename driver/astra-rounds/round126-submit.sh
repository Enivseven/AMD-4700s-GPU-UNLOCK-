#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != 9645402f-ae88-4362-9839-4d586dcb2c6e
test "$(cat /proc/sys/kernel/random/boot_id)" != e306bb49-f7ab-464b-a71f-7e5c966120dc
cd /home/user/4700s-astra-brief
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(head -1 round126-state.txt)"
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test "$(cat "$p/device")" = 0x13fd
test "$(cat "$p/power_state")" = D0
test "$(cat /sys/module/amdgpu/parameters/prime_compute_bind)" = Y
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = 644e32fabcf908524dbf0c1047fbd7055bb47425
test "$(cat /sys/module/amdgpu/parameters/prime_wide_mqd)" = Y
test "$(cat /proc/sys/kernel/random/boot_id)" != c974b45f-abf2-4ee6-bd62-43a827a3f70a
python3 -I round126-check.py round126-run.log
for target in "$@"; do
    [[ "$target" =~ ^[0-9]+$ ]] && ((target<=241)) || exit 1
    out=round126-target-$target.log
    test ! -e "$out"
    cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
    test -n "$cursor"
    rc=0
    printf '%s\n' "$target" >"$p/compute_test" || rc=$?
    sleep .15
    journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >"$out"
    if test "$rc" != 0; then tail -12 "$out"; exit 1; fi
    python3 -I round126-check.py "$out" "$target"
done
