#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round79-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round79-run.log
sha256sum -c round79.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round79.cursor
test -s round79.cursor
cat /proc/sys/kernel/random/boot_id >round79-state.txt
rc=0
sudo -k bash "$PWD/round79-once.sh" "$ko" >>round79-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round79.cursor)" -o short-monotonic >round79-run.log
echo "runner rc=$rc"
grep -E 'ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round79-run.log |tail -33 || true
head -13 round79-state.txt |cut -c1-245
exit "$rc"
