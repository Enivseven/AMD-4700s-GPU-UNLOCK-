#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round76-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round76-run.log
sha256sum -c round76.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round76.cursor
test -s round76.cursor
cat /proc/sys/kernel/random/boot_id >round76-state.txt
rc=0
sudo -k bash "$PWD/round76-once.sh" "$ko" >>round76-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round76.cursor)" -o short-monotonic >round76-run.log
echo "runner rc=$rc"
grep -E 'ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round76-run.log |tail -19 || true
head -13 round76-state.txt |cut -c1-245
exit "$rc"
