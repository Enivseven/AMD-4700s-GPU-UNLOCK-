from pathlib import Path as P
import subprocess
ko=P('round125.sha256').read_text().split()[1]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','post.py','submit.sh']:
 s=P('round124-'+f).read_text().replace('round124','round125').replace('r124-once','r125-once').replace(P('round124.sha256').read_text().split()[0],P('round125.sha256').read_text().split()[0]).replace('1520aec19df0c8d049507c76c0411c85cef7541d',bid).replace('target<=41','target<=81')
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != e306bb49-f7ab-464b-a71f-7e5c966120dc\n',1) if f.endswith('.sh') else s
 if f=='once.sh':assert P('round125.sha256').read_text().split()[0] in s
 if f=='submit.sh':assert bid in s
 P('round125-'+f).write_text(s)
