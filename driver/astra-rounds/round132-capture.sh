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
ko=$(cat round132-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round132-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 1edded11-6bab-47eb-946f-21db4e3cd7c1
sha256sum -c round132.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round132.cursor
test -s round132.cursor
cat /proc/sys/kernel/random/boot_id >round132-state.txt
rc=0
sudo -k bash "$PWD/round132-once.sh" "$ko" >>round132-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round132.cursor)" -o short-monotonic >round132-run.log
echo "runner rc=$rc"
grep -E 'bound122 |vm119 |sched119 |native115 |irq114 |shader119 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round132-run.log |tail -80 || true
head -13 round132-state.txt |cut -c1-245
exit "$rc"
