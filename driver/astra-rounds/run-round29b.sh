#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ko="$HOME/.cache/4700s-round4.XBDwQHE5/round29.ko"
dev=/sys/bus/pci/devices/0000:01:00.0
fail() { echo "$*" >&2; exit 1; }
[[ $# == 1 && ( $1 == --observe || $1 == --check ) ]] || fail 'Explicit --observe required. Experimental GPU initialization can hang the machine. Save work first.'
boot=$(cat /proc/sys/kernel/random/boot_id)
[[ "$boot" == 6cb9c3ed-4f86-47dd-ab44-2982dca34019 ]] || fail 'Different boot. Check initialization history first.'
[[ $(cat "$dev/vendor") == 0x1002 && $(cat "$dev/device") == 0x13fd && ! -L "$dev/driver" ]] || fail 'Unexpected or bound GPU'
[[ $(modinfo -F vermagic "$ko") == "$(uname -r) "* ]] || fail 'Kernel mismatch'
echo "21f99f04bdb09a248c7d789d202022a9f0f6b90c81052829f2b4fb289b3dd8f7  $ko" | sha256sum --check -
[[ $(cat /sys/module/amdgpu/initstate) == live && $(cat /sys/module/amdgpu/refcnt) == 0 ]] || fail 'Module not idle'
[[ -d /sys/bus/pci/drivers/amdgpu && -z $(find /sys/bus/pci/drivers/amdgpu -name '????:??:??.?' -print) ]] || fail 'Another GPU is using amdgpu'
marker=".round29b-$boot.started"
[[ ! -e "$marker" ]] || fail 'Round 29B already started. Inspect the saved capture.'
if [[ $1 == --check ]]; then
    echo 'Local preflight passed. No hardware changes. Journal history will be checked again at trial time.'
    exit 0
fi
out="round29b-$(date +%Y%m%d-%H%M%S).log"
sudo -v
cursor=$(sudo journalctl -k -b -n1 --no-pager --show-cursor -o cat | sed -n 's/^-- cursor: //p')
[[ "$cursor" == s=* ]] || fail 'Missing journal cursor'
echo "Saving $PWD/$out"
history=$(sudo journalctl -k -b -o cat --no-pager) || fail 'Cannot verify journal history'
grep -Fq '4700S prime: GUS result en=0x1 credits=0x3f3fff err=0x300 status3=0x10000000 polls=100' <<<"$history" || fail 'Missing round 17 readback'
grep -Fq '4700S prime: round=28 probe=1' <<<"$history" || fail 'Missing round 28 probe'
grep -Fq '4700S prime: placement bo=0x46fd80000 offset=0x15000 ic=0x46fd95000' <<<"$history" || fail "Missing placement A"
if grep -Fq "4700S prime: placement bo=0x46fd80000 offset=0x1000 " <<<"$history"; then
    fail 'Round 29B already attempted on this boot. Inspect the log before any further trial.'
fi
grep -Fq '4700S prime: fill result=0 updated=15' <<<"$history" || fail 'Missing range baseline'
unset history
sudo python3 - <<'DF'
import os,struct
from pathlib import Path
p=Path('/sys/bus/pci/devices/0000:00:18.0')
if (p/'vendor').read_text().strip()!='0x1022' or (p/'device').read_text().strip()!='0x13f0': raise SystemExit('DF mismatch')
f=os.open(p/'config',os.O_RDONLY)
for r,v in [(0x104,0x80000001),(0x110,0x1f),(0x114,0x47000),(0x118,0),(0x11c,0)]:
 if struct.unpack('<I',os.pread(f,4,r))[0]!=v: raise SystemExit('DF range changed')
os.close(f)
DF
( set -C; printf '%s\n' "$out" > "$marker" ) || fail 'Could not reserve a single attempt'
sync "$marker"
sudo rmmod amdgpu
rc=0
sudo insmod "$ko" discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 cg_mask=0 pg_mask=0 prime_gl2_mode=1 prime_gl2a_upper=1 prime_tcc_trial=0 prime_vm_mode=1 prime_utcl1_pair=0 prime_local_fw=1 prime_gus_observe=1 prime_map_observe=1 prime_pfp_pages=1 || rc=$?
sleep 2
sudo journalctl -k -b --after-cursor="$cursor" --no-pager -o short-monotonic > "$out"
grep -E '4700S (prime: (round=|map |placement |GUS |local |phase=|iu phase=|link phase=|sdp phase=|op=|walker .*(GUS_|GCEA_MISC)|gfxhub FB)|perf: (alias |cha\[|chc\[|window=|check gl2|gl2c|gl2a|late gl2a|route |skipped))|probe with driver|gfx ring test|BUG:|Oops:|Timeout waiting' "$out" || true
if grep -Eq 'BUG:|Oops:|kernel panic' "$out"; then
    echo 'Kernel failure. Stop and inspect the capture.'
    exit 1
elif grep -Eq 'GUS observe stopped|GUS observe rejected' "$out"; then
    echo 'Stopped before PRIME. Inspect GUS readback before any further changes.'
    exit 1
elif grep -Fq 'primed=0' "$out"; then
    echo 'PRIME timed out. Module insertion alone does not establish probe success.'
    exit 1
elif grep -Fq 'map diagnostic stop' "$out" && grep -Fq 'primed=1' "$out"; then
    echo 'PRIME succeeded. Intentional stop before CP execution.'
else
    fail 'No verified PRIME. Inspect saved log.'
fi
exit "$rc"
