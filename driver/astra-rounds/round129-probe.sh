#!/bin/bash
set -eu
test "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40
cd /home/user/4700s-astra-brief
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
sha256sum -c round129-evidence.sha256
bash round129-capture.sh
python3 -I round127-check.py round129-run.log
# Matched empty WGP0 and WGP1 controls, then checked scalar reports.
sudo bash "$PWD/round129-submit.sh" 62 64 144 124
