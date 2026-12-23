#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round81-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round82-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != d3845945-a3a1-4123-a965-bbaa47a5d663
sha256sum -c round82.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round82.cursor
test -s round82.cursor
cat /proc/sys/kernel/random/boot_id >round82-state.txt
rc=0
sudo -k bash "$PWD/round82-once.sh" "$ko" >>round82-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round82.cursor)" -o short-monotonic >round82-run.log
echo "runner rc=$rc"
grep -E 'ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round82-run.log |tail -50 || true
head -13 round82-state.txt |cut -c1-245
exit "$rc"
