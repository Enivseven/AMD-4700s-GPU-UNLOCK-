from pathlib import Path as P
import subprocess
ko=P('round127.sha256').read_text().split()[1]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','post.py','submit.sh']:
 s=P('round126-'+f).read_text().replace('round126','round127').replace('r126-once','r127-once').replace(P('round126.sha256').read_text().split()[0],P('round127.sha256').read_text().split()[0]).replace('644e32fabcf908524dbf0c1047fbd7055bb47425',bid).replace('target<=81','target<=241')
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != 03da6989-eaab-43d1-983c-b39e6f983f02\n',1) if f.endswith('.sh') else s
 if f=='once.sh':assert P('round127.sha256').read_text().split()[0] in s
 if f=='submit.sh':assert bid in s
 if f=='submit.sh':
  s=s.replace('    python3 -I round127-check.py "$out"', '    if ((target>=42)); then python3 -I round127-tcp.py "$out" "$target" post; fi\n    python3 -I round127-check.py "$out"')
 P('round127-'+f).write_text(s)
