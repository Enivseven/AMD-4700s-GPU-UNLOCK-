#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round87-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round87-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 39fee88f-46aa-4791-9cae-d8b9f55f7319
sha256sum -c round87.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round87.cursor
test -s round87.cursor
cat /proc/sys/kernel/random/boot_id >round87-state.txt
rc=0
sudo -k bash "$PWD/round87-once.sh" "$ko" >>round87-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round87.cursor)" -o short-monotonic >round87-run.log
echo "runner rc=$rc"
grep -E 'jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round87-run.log |tail -80 || true
head -13 round87-state.txt |cut -c1-245
exit "$rc"
