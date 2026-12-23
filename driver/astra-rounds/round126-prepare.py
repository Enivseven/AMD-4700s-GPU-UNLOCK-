from pathlib import Path as P
import subprocess
ko=P('round126.sha256').read_text().split()[1]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','post.py','submit.sh']:
 s=P('round125-'+f).read_text().replace('round125','round126').replace('r125-once','r126-once').replace(P('round125.sha256').read_text().split()[0],P('round126.sha256').read_text().split()[0]).replace('7ed15474230b1ccba2fb24d0beea654d2d8a917f',bid).replace('target<=81','target<=241')
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != 9645402f-ae88-4362-9839-4d586dcb2c6e\n',1) if f.endswith('.sh') else s
 if f=='once.sh':assert P('round126.sha256').read_text().split()[0] in s
 if f=='submit.sh':assert bid in s
 P('round126-'+f).write_text(s)
