#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
ko=$(cat round89-build-dir.txt)/amd/amdgpu/amdgpu.ko
test ! -e round89-run.log
test "$(cat /proc/sys/kernel/random/boot_id)" != 8bfe59cc-ccfb-4588-9b6f-49bb7a510653
sha256sum -c round89.sha256
journalctl -k -b -n 1 --show-cursor --no-pager | sed -n 's/^-- cursor: //p' > round89.cursor
test -s round89.cursor
cat /proc/sys/kernel/random/boot_id >round89-state.txt
rc=0
sudo -k bash "$PWD/round89-once.sh" "$ko" >>round89-state.txt || rc=$?
sleep 1
journalctl -k -b --no-pager --after-cursor="$(cat round89.cursor)" -o short-monotonic >round89-run.log
echo "runner rc=$rc"
grep -E 'kiq89 |KIQ |MEC debug|ring88 |jt87 |ring86 |jt85 |ring84 |ring83 |ring81 |ring80 |ring79 |aux78 |ring77 |ring76 |gfx ring test|CP debug: enable=.*post|failed to|FAULT_STS|tcc window|gl2c_enabled|prime: op=|perf: gl2c\[[02]\]|MODE1|probe with|BUG:|WARNING:' round89-run.log |tail -80 || true
head -13 round89-state.txt |cut -c1-245
exit "$rc"
