#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round84-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round84-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 7af33b43-effd-4201-98c1-af13a26ce052
sha256sum -c round84.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round84.cursor
test -s round84.cursor
cat /proc/sys/kernel/random/boot_id >round84-state.txt
rc=0
sudo -k bash "$PWD/round84-once.sh" "$ko" >>round84-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round84.cursor)" -o short-monotonic >round84-run.log
echo "runner rc=$rc"
grep -E 'ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round84-run.log |tail -80 || true
head -13 round84-state.txt |cut -c1-245
exit "$rc"
