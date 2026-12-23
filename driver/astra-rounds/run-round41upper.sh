#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ko="$HOME/.cache/4700s-round4.XBDwQHE5/round41.ko"
dev=/sys/bus/pci/devices/0000:01:00.0
fail() { echo "$*" >&2; exit 1; }
[[ $# == 1 && ( $1 == --test-tcc16 || $1 == --check ) ]] || fail 'Explicit --test-tcc16 required. Experimental GPU initialization can hang the machine. Save work first.'
boot=$(cat /proc/sys/kernel/random/boot_id)
[[ "$boot" == 6cb9c3ed-4f86-47dd-ab44-2982dca34019 ]] || fail 'Different boot. Check initialization history first.'
[[ $(cat "$dev/vendor") == 0x1002 && $(cat "$dev/device") == 0x13fd && ! -L "$dev/driver" ]] || fail 'Unexpected or bound GPU'
[[ $(modinfo -F vermagic "$ko") == "$(uname -r) "* ]] || fail 'Kernel mismatch'
echo "1197cb714843d3fa9de33200b9ab89aa1d116ec3524addc85f0a56bb713c61d9  $ko" | sha256sum --check -
[[ $(cat /sys/module/amdgpu/initstate) == live && $(cat /sys/module/amdgpu/refcnt) == 0 ]] || fail 'Module not idle'
[[ -d /sys/bus/pci/drivers/amdgpu && -z $(find /sys/bus/pci/drivers/amdgpu -name '????:??:??.?' -print) ]] || fail 'Another GPU is using amdgpu'
marker=".round41upper-$boot.started"
[[ ! -e "$marker" ]] || fail 'Round 41 already started. Inspect the saved capture.'
if [[ $1 == --check ]]; then
    echo 'Local preflight passed. No hardware changes. Journal history will be checked again at trial time.'
    exit 0
fi
out="round41upper-$(date +%Y%m%d-%H%M%S).log"
sudo -v
cursor=$(sudo journalctl -k -b -n1 --no-pager --show-cursor -o cat | sed -n 's/^-- cursor: //p')
[[ "$cursor" == s=* ]] || fail 'Missing journal cursor'
echo "Saving $PWD/$out"
history=$(sudo journalctl -k -b -o cat --no-pager) || fail 'Cannot verify journal history'
grep -Fq '4700S prime: GUS result en=0x1 credits=0x3f3fff err=0x300 status3=0x10000000 polls=100' <<<"$history" || fail 'Missing round 17 readback'
grep -Fq '4700S prime: round=34 probe=1' <<<"$history" || fail 'Missing round 34 probe'
if grep -Eq '4700S perf: gl2a\[0\] dest4=' <<<"$history"; then
    fail 'Round 41 already attempted on this boot. Inspect the log before any further trial.'
fi
grep -Fq '4700S prime: fill result=0 updated=15' <<<"$history" || fail 'Missing range baseline'
grep -Fq "4700S prime: decoder trial ret=0 writes=176" <<<"$history" || fail "Missing decoder baseline"
grep -Fq 'tcc0 immediate=0xfffeff00 delayed=0xfffeff00 restored=0xffffff00 final=0xffffff00 user=0x0' <<<"$history" || fail 'Missing TCC0 restore'
grep -Fq '4700S prime: round=41 probe=1' <<<"$history" || fail 'Missing round 41'
grep -Fq 'tcc immediate=0xff00 delayed=0xff00 restored=0xffffff00 final=0xffffff00 user=0x0' <<<"$history" || fail 'Missing full restore'
grep -Fq '4700S perf: gl2a[0] dest0=0 dest1=0 dest2=0 dest3=0' <<<"$history" || fail 'Missing lower window'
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
sudo insmod "$ko" discovery=2 dc=0 fw_load_type=0 ipd_13fd_no_vbios=1 ipd_13fd_cyan2_profile=1 async_gfx_ring=0 num_kcq=0 ip_block_mask=0xef vm_update_mode=3 cg_mask=0 pg_mask=0 prime_gl2_mode=1 prime_gl2a_upper=1 prime_tcc_trial=0 prime_tcc_window=1 prime_vm_mode=1 prime_utcl1_pair=0 prime_local_fw=1 prime_gus_observe=1 prime_map_observe=1 prime_pfp_pages=0 || rc=$?
sleep 2
sudo journalctl -k -b --after-cursor="$cursor" --no-pager -o short-monotonic > "$out"
grep -E '4700S (perf: (round=41|tcc)|prime: (TCC|GUS observe|local PFP|op=))|probe with driver|BUG:|WARNING:|Oops:' "$out" || true
if grep -Eq 'BUG:|WARNING:|Oops:|kernel panic|unexpected TCC' "$out"; then fail 'Unexpected kernel state'; fi
grep -Fq '4700S prime: TCC diagnostic stop before CP unhalt' "$out" || fail 'Missing stop'
grep -Fq 'restored=0xffffff00 final=0xffffff00 user=0x0' "$out" || fail 'Restore unconfirmed'
grep -Fq 'tcc window ran=1 after=0xff00 user_after=0x0' "$out" || fail 'Window failed'
grep -Fq '4700S prime: op=' "$out" || fail 'No result'
exit "$rc" 
