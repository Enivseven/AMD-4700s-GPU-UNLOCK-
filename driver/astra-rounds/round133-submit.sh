#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != 62f357cd-2fcc-44bd-8ab8-c29ec29f471b
test "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
test "$(cat /proc/sys/kernel/random/boot_id)" != 03da6989-eaab-43d1-983c-b39e6f983f02
test "$(cat /proc/sys/kernel/random/boot_id)" != 9645402f-ae88-4362-9839-4d586dcb2c6e
test "$(cat /proc/sys/kernel/random/boot_id)" != e306bb49-f7ab-464b-a71f-7e5c966120dc
cd /home/user/4700s-astra-brief
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(head -1 round133-state.txt)"
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test "$(cat "$p/device")" = 0x13fd
test "$(cat "$p/power_state")" = D0
test "$(cat /sys/module/amdgpu/parameters/prime_compute_bind)" = Y
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = 59cc2ae996b53b1ce9a4861f2b2c0a117f759763
test "$(cat /sys/module/amdgpu/parameters/prime_wide_mqd)" = Y
test "$(cat /proc/sys/kernel/random/boot_id)" != c974b45f-abf2-4ee6-bd62-43a827a3f70a
python3 -I round133-base.py round133-run.log
test "$(cat /sys/module/amdgpu/parameters/prime_pair129)" = Y
for target in "$@"; do
    [[ "$target" =~ ^[1-9][0-9]{0,2}$ ]] || exit 1
    ((target<=40 || (target>=910 && target<=913) || (target>=304 && target<=320 && target%4==0))) || exit 1
    out=round133-target-$target.log
    test ! -e "$out"
    if ((target>=304 && target<=320)); then
        for i in {1..39..2} 913; do
            python3 -I round133-check.py "round133-target-$i.log" "$i" >/dev/null
        done
        for ((i=304;i<target;i+=4)); do
            python3 -I round133-check.py "round133-target-$i.log" "$i" >/dev/null
        done
    fi
    cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
    test -n "$cursor"
    echo "starting $target boot=$(head -1 round133-state.txt)" >"$out"
    sync -f "$out"
    python3 -I round133-cool.py
    rc=0
    printf '%s\n' "$target" >"$p/compute_test" || rc=$?
    sleep .25
    journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >>"$out"
    sync -f "$out"
    if test "$rc" != 0; then tail -12 "$out"; exit 1; fi
    python3 -I round133-check.py "$out" "$target"
done
