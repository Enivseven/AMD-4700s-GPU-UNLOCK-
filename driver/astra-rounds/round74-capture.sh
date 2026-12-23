#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round74-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round74-run.log
sha256sum -c round74.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round74.cursor
test -s round74.cursor
cat /proc/sys/kernel/random/boot_id >round74-state.txt
rc=0
sudo -k bash "$PWD/round74-once.sh" "$ko" >>round74-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round74.cursor)" -o short-monotonic >round74-run.log
echo "runner rc=$rc"
grep -E 'atom74 |prime: op=|MODE1|probe with|BUG:|WARNING:' round74-run.log |tail -19 || true
head -13 round74-state.txt |cut -c1-245
exit "$rc"
