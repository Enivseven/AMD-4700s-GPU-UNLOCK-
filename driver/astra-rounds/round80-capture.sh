#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round80-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round80-run.log
sha256sum -c round80.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round80.cursor
test -s round80.cursor
cat /proc/sys/kernel/random/boot_id >round80-state.txt
rc=0
sudo -k bash "$PWD/round80-once.sh" "$ko" >>round80-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round80.cursor)" -o short-monotonic >round80-run.log
echo "runner rc=$rc"
grep -E 'ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round80-run.log |tail -45 || true
head -13 round80-state.txt |cut -c1-245
exit "$rc"
