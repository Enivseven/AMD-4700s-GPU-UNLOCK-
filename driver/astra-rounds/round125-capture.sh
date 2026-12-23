#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != e306bb49-f7ab-464b-a71f-7e5c966120dc
cd /home/user/4700s-astra-brief
ko=$(cat round125-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round125-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 1edded11-6bab-47eb-946f-21db4e3cd7c1
sha256sum -c round125.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round125.cursor
test -s round125.cursor
cat /proc/sys/kernel/random/boot_id >round125-state.txt
rc=0
sudo -k bash "$PWD/round125-once.sh" "$ko" >>round125-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round125.cursor)" -o short-monotonic >round125-run.log
echo "runner rc=$rc"
grep -E 'bound122 |vm119 |sched119 |native115 |irq114 |shader119 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round125-run.log |tail -80 || true
head -13 round125-state.txt |cut -c1-245
exit "$rc"
