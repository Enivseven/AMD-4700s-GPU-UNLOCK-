#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round75-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round75-run.log
sha256sum -c round75.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round75.cursor
test -s round75.cursor
cat /proc/sys/kernel/random/boot_id >round75-state.txt
rc=0
sudo -k bash "$PWD/round75-once.sh" "$ko" >>round75-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round75.cursor)" -o short-monotonic >round75-run.log
echo "runner rc=$rc"
grep -E 'atom75 |atom74 .*s2=|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round75-run.log |tail -19 || true
head -13 round75-state.txt |cut -c1-245
exit "$rc"
