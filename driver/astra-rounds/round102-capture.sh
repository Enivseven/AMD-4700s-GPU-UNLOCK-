#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round102-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round102-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 745eeac5-7f01-43b8-9e37-0d2e27b8bbee
sha256sum -c round102.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round102.cursor
test -s round102.cursor
cat /proc/sys/kernel/random/boot_id >round102-state.txt
rc=0
sudo -k bash "$PWD/round102-once.sh" "$ko" >>round102-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round102.cursor)" -o short-monotonic >round102-run.log
echo "runner rc=$rc"
grep -E 'shader102 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round102-run.log |tail -80 || true
head -13 round102-state.txt |cut -c1-245
exit "$rc"
