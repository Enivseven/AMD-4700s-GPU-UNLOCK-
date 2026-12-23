#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round96-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round96-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != cb7aa63b-65d5-4411-adf2-f92988ac1353
sha256sum -c round96.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round96.cursor
test -s round96.cursor
cat /proc/sys/kernel/random/boot_id >round96-state.txt
rc=0
sudo -k bash "$PWD/round96-once.sh" "$ko" >>round96-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round96.cursor)" -o short-monotonic >round96-run.log
echo "runner rc=$rc"
grep -E 'shader96 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round96-run.log |tail -80 || true
head -13 round96-state.txt |cut -c1-245
exit "$rc"
