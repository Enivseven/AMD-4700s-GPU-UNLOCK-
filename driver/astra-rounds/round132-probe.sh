#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]
test "$(cat /proc/sys/kernel/random/boot_id)" != 62f357cd-2fcc-44bd-8ab8-c29ec29f471b
test "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40
cd /home/user/4700s-astra-brief
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
sha256sum -c round132-evidence.sha256
bash round132-capture.sh
python3 -I round127-check.py round132-run.log
python3 -I round131-input.py round132-run.log
sudo bash "$PWD/round132-submit.sh" 913 23 3 25 5 1 21 11 31 13 33 7 27 9 29 15 35 17 37 19 39
