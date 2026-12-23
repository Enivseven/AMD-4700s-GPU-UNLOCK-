#!/bin/bash
set -eu
cd /home/user/4700s-astra-brief
test "$(cat /proc/sys/kernel/random/boot_id)" != bcdf6042-c644-4c73-9f89-e06473373f5b
sha256sum -c round128-evidence.sha256
bash round128-capture.sh
python3 -I round127-check.py round128-run.log
# SE1 SA0 bit 0 control, then bit 2. Run arithmetic only after completion.
sudo bash "$PWD/round128-submit.sh" 62 64 104 144
