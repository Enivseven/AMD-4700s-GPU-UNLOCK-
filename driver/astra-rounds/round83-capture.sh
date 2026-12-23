#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round83-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round83-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != dcdc55cf-6c3b-4d1c-878c-1526e408b210
sha256sum -c round83.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round83.cursor
test -s round83.cursor
cat /proc/sys/kernel/random/boot_id >round83-state.txt
rc=0
sudo -k bash "$PWD/round83-once.sh" "$ko" >>round83-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round83.cursor)" -o short-monotonic >round83-run.log
echo "runner rc=$rc"
grep -E 'ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round83-run.log |tail -80 || true
head -13 round83-state.txt |cut -c1-245
exit "$rc"
