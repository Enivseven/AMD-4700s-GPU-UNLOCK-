#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != 62f357cd-2fcc-44bd-8ab8-c29ec29f471b
test "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
test "$(cat /proc/sys/kernel/random/boot_id)" != 03da6989-eaab-43d1-983c-b39e6f983f02
test "$(cat /proc/sys/kernel/random/boot_id)" != 9645402f-ae88-4362-9839-4d586dcb2c6e
test "$(cat /proc/sys/kernel/random/boot_id)" != e306bb49-f7ab-464b-a71f-7e5c966120dc
cd /home/user/4700s-astra-brief
p=/sys/bus/pci/devices/0000:01:00.0
test "$(cat /proc/sys/kernel/random/boot_id)" = "$(head -1 round130-state.txt)"
test "$(basename "$(readlink -f "$p/driver")")" = amdgpu
test "$(cat "$p/device")" = 0x13fd
test "$(cat "$p/power_state")" = D0
test "$(cat /sys/module/amdgpu/parameters/prime_compute_bind)" = Y
test "$(od -An -tx1 -j16 /sys/module/amdgpu/notes/.note.gnu.build-id |tr -d ' \n')" = bd5dd58cec460966efdfabc602cb26bf7b39c30b
test "$(cat /sys/module/amdgpu/parameters/prime_wide_mqd)" = Y
test "$(cat /proc/sys/kernel/random/boot_id)" != c974b45f-abf2-4ee6-bd62-43a827a3f70a
python3 -I round127-check.py round130-run.log
test "$(cat /sys/module/amdgpu/parameters/prime_pair129)" = Y
batch=0
for target in "$@"; do
    [[ "$target" =~ ^[0-9]+$ ]] && ((target==0 || (target>=42 && target<=241))) || exit 1
    out=round130-target-$target.log
    if ((target==0)); then
        batch=$((batch+1))
        out=round130-batch-$batch.log
    fi
    test ! -e "$out"
    cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
    test -n "$cursor"
    rc=0
    printf '%s\n' "$target" >"$p/compute_test" || rc=$?
    sleep .15
    journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >"$out"
    if ((target>=42)); then python3 -I round129-pair.py "$out" "$target"; fi
    if test "$rc" != 0; then tail -12 "$out"; exit 1; fi
    if ((target>=42)); then python3 -I round127-tcp.py "$out" "$target" post; fi
    python3 -I round127-check.py "$out" "$target"
    if ((target==0)); then python3 -I round130-chain.py "$batch"; fi
done
