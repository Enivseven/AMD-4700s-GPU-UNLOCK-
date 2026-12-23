#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round86-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round86-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != ac0afc5a-0f79-4975-aeea-078bc5c640ac
sha256sum -c round86.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round86.cursor
test -s round86.cursor
cat /proc/sys/kernel/random/boot_id >round86-state.txt
rc=0
sudo -k bash "$PWD/round86-once.sh" "$ko" >>round86-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round86.cursor)" -o short-monotonic >round86-run.log
echo "runner rc=$rc"
grep -E 'ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round86-run.log |tail -80 || true
head -13 round86-state.txt |cut -c1-245
exit "$rc"
