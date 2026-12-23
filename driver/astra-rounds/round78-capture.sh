#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round78-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round78-run.log
sha256sum -c round78.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round78.cursor
test -s round78.cursor
cat /proc/sys/kernel/random/boot_id >round78-state.txt
rc=0
sudo -k bash "$PWD/round78-once.sh" "$ko" >>round78-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round78.cursor)" -o short-monotonic >round78-run.log
echo "runner rc=$rc"
grep -E 'aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round78-run.log |tail -30 || true
head -13 round78-state.txt |cut -c1-245
exit "$rc"
