from pathlib import Path as P
import subprocess
sha,ko=P('round133.sha256').read_text().split()[:2]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','submit.sh','probe.sh','monitor.py']:
 s=P('round132-'+f).read_text().replace('round132','round133').replace('r132-once','r133-once').replace('round127-check.py','round133-base.py').replace(P('round132.sha256').read_text().split()[0],sha).replace('564412aa0232ac4e7167e856ceaa72377b5d6b70',bid)
 if f=='once.sh':
  a=s.index('if journalctl')
  b=s.index('test "$(cat "$p/vendor"',a)
  s=s[:a]+'''test "$boot" = "$(head -1 round132-state.txt)"
grep -q 'bound122 unmap=0 issued=1 check=0 stop=0' round132-stop.log
grep -q 'kiq89 stop active=0x0' round132-stop.log
grep -q 'vm119 released' round132-stop.log
test "$(journalctl -k -b -o cat --no-pager -g 'bound122 unmap=|bound122 compute-only ready|kernel BUG|Oops:|stop unconfirmed|hardware fence pending' |tail -1 |grep -c 'bound122 unmap=0 issued=1 check=0 stop=0')" = 1
'''+s[b:]
  s=s.replace('e28a34fc238d2b97552fb030ae9ca328c70d71aa','564412aa0232ac4e7167e856ceaa72377b5d6b70')
  s=s.replace('test "$(cat "$p/power_state")" = D0','''case "$(cat "$p/power_state")" in
 D0) ;;
 unknown) test "$(setpci -s 0000:01:00.0 CAP_PM+4.W COMMAND.W VENDOR_ID.W DEVICE_ID.W |paste -sd:)" = 0000:0003:1002:13fd ;;
 *) exit 1 ;;
esac''')
  assert sha in s
 if f=='submit.sh':
  assert bid in s
  s=s.replace('    rc=0','    python3 -I round133-cool.py\n    rc=0')
 if f=='once.sh':s=s.replace('mkdir /run/', 'python3 -I round133-cool.py\nmkdir /run/')
 if f=='probe.sh':s=s.split('sudo bash')[0]+'''sudo bash "$PWD/round133-submit.sh" 913 1 11 13 15 17 19 31 33 35 37 39 21 3 23 5 25 7 27 9 29
'''
 P('round133-'+f).write_text(s)
