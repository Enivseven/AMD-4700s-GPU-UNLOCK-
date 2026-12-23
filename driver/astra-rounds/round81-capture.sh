#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round81-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round81-run.log
sha256sum -c round81.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round81.cursor
test -s round81.cursor
cat /proc/sys/kernel/random/boot_id >round81-state.txt
rc=0
sudo -k bash "$PWD/round81-once.sh" "$ko" >>round81-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round81.cursor)" -o short-monotonic >round81-run.log
echo "runner rc=$rc"
grep -E 'ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round81-run.log |tail -50 || true
head -13 round81-state.txt |cut -c1-245
exit "$rc"
