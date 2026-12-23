from pathlib import Path as P
import subprocess
sha,ko=P('round132.sha256').read_text().split()[:2]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','submit.sh','probe.sh']:
 s=P('round131-'+f).read_text().replace('round131','round132').replace('r131-once','r132-once').replace('round132-input.py','round131-input.py').replace(P('round131.sha256').read_text().split()[0],sha).replace('cb58b814093982353f2c6819910a060a43a7f21e',bid)
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]\n',1)
 if f=='once.sh':assert sha in s
 if f=='submit.sh':
  assert bid in s
  s=s.split('batch=0')[0]+r'''for target in "$@"; do
    [[ "$target" =~ ^[1-9][0-9]{0,2}$ ]] || exit 1
    ((target<=40 || (target>=910 && target<=913) || (target>=304 && target<=320 && target%4==0))) || exit 1
    out=round132-target-$target.log
    test ! -e "$out"
    if ((target>=304 && target<=320)); then
        for i in {1..39..2} 913; do
            python3 -I round132-check.py "round132-target-$i.log" "$i" >/dev/null
        done
        for ((i=304;i<target;i+=4)); do
            python3 -I round132-check.py "round132-target-$i.log" "$i" >/dev/null
        done
    fi
    cursor=$(journalctl -k -b -n1 --show-cursor --no-pager |sed -n 's/^-- cursor: //p')
    test -n "$cursor"
    echo "starting $target boot=$(head -1 round132-state.txt)" >"$out"
    sync -f "$out"
    rc=0
    printf '%s\n' "$target" >"$p/compute_test" || rc=$?
    sleep .25
    journalctl -k -b --no-pager -o short-monotonic --after-cursor="$cursor" >>"$out"
    sync -f "$out"
    if test "$rc" != 0; then tail -12 "$out"; exit 1; fi
    python3 -I round132-check.py "$out" "$target"
done
'''
 if f=='probe.sh':
  s=s.split('batches=')[0]+'''sudo bash "$PWD/round132-submit.sh" 913 23 3 25 5 1 21 11 31 13 33 7 27 9 29 15 35 17 37 19 39
'''
 P('round132-'+f).write_text(s)
