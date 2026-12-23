#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round98-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round98-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 03b82001-73fa-416d-aff9-412d0a96108f
sha256sum -c round98.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round98.cursor
test -s round98.cursor
cat /proc/sys/kernel/random/boot_id >round98-state.txt
rc=0
sudo -k bash "$PWD/round98-once.sh" "$ko" >>round98-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round98.cursor)" -o short-monotonic >round98-run.log
echo "runner rc=$rc"
grep -E 'shader98 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round98-run.log |tail -80 || true
head -13 round98-state.txt |cut -c1-245
exit "$rc"
