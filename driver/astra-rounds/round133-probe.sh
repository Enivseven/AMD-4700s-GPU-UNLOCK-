#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != 62f357cd-2fcc-44bd-8ab8-c29ec29f471b
test "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40
cd /home/user/4700s-astra-brief
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
sha256sum -c round133-evidence.sha256
bash round133-capture.sh
python3 -I round133-base.py round133-run.log
python3 -I round131-input.py round133-run.log
sudo bash "$PWD/round133-submit.sh" 913 1 11 13 15 17 19 31 33 35 37 39 21 3 23 5 25 7 27 9 29
