#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round90-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round90-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 8bfe59cc-ccfb-4588-9b6f-49bb7a510653
sha256sum -c round90.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round90.cursor
test -s round90.cursor
cat /proc/sys/kernel/random/boot_id >round90-state.txt
rc=0
sudo -k bash "$PWD/round90-once.sh" "$ko" >>round90-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round90.cursor)" -o short-monotonic >round90-run.log
echo "runner rc=$rc"
grep -E 'mec90 |kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round90-run.log |tail -80 || true
head -13 round90-state.txt |cut -c1-245
exit "$rc"
