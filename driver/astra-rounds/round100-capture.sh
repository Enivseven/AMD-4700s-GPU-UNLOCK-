#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round100-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round100-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 33a56867-3429-4ae8-8ac3-4e4a8ec73e5b
sha256sum -c round100.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round100.cursor
test -s round100.cursor
cat /proc/sys/kernel/random/boot_id >round100-state.txt
rc=0
sudo -k bash "$PWD/round100-once.sh" "$ko" >>round100-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round100.cursor)" -o short-monotonic >round100-run.log
echo "runner rc=$rc"
grep -E 'shader100 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round100-run.log |tail -80 || true
head -13 round100-state.txt |cut -c1-245
exit "$rc"
