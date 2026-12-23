#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round110-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round111-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != d45afb01-61ec-4775-a940-9f0b7cb0adab
sha256sum -c round111.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round111.cursor
test -s round111.cursor
cat /proc/sys/kernel/random/boot_id >round111-state.txt
rc=0
sudo -k bash "$PWD/round111-once.sh" "$ko" >>round111-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round111.cursor)" -o short-monotonic >round111-run.log
echo "runner rc=$rc"
grep -E 'shader110 |kcq93 |kiq92 |mec91 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round111-run.log |tail -80 || true
head -13 round111-state.txt |cut -c1-245
exit "$rc"
