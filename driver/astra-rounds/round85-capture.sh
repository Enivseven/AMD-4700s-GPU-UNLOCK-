#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round85-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round85-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != df30e8d1-107e-4d04-ac77-be5c11c8ee17
sha256sum -c round85.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round85.cursor
test -s round85.cursor
cat /proc/sys/kernel/random/boot_id >round85-state.txt
rc=0
sudo -k bash "$PWD/round85-once.sh" "$ko" >>round85-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round85.cursor)" -o short-monotonic >round85-run.log
echo "runner rc=$rc"
grep -E 'jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round85-run.log |tail -80 || true
head -13 round85-state.txt |cut -c1-245
exit "$rc"
