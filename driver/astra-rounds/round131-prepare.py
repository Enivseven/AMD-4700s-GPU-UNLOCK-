from pathlib import Path as P
import subprocess
sha,ko=P('round131.sha256').read_text().split()[:2]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','submit.sh','probe.sh','chain.py']:
 s=P('round130-'+f).read_text().replace('round130','round131').replace('r130-once','r131-once').replace('round129.sha256','round131.sha256').replace('round129-build-dir','round131-build-dir').replace(P('round129.sha256').read_text().split()[0],sha).replace('bd5dd58cec460966efdfabc602cb26bf7b39c30b',bid)
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != [REDACTED_UUID]\n',1)
 if f=='once.sh':assert sha in s
 if f=='submit.sh':
  assert bid in s
  s=s.replace('((target==0 || (target>=42 && target<=241)))','((target==0))')
  s=s.replace('    if ((target==0)); then python3', '    python3 -I round131-input.py "$out"\n    if ((target==0)); then python3')
 if f=='probe.sh':
  s=s.split('# 24 checked')[0]+'''python3 -I round131-input.py round131-run.log
batches=()
for ((i=0;i<24;i++)); do batches+=(0); done
sudo bash "$PWD/round131-submit.sh" "${batches[@]}"
'''
 P('round131-'+f).write_text(s)
