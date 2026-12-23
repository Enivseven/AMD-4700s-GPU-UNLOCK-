from pathlib import Path as P
import subprocess
sha,ko=P('round129.sha256').read_text().split()[:2]
bid=subprocess.check_output(['readelf','-n',ko],text=True).split('Build ID: ')[1].split()[0]
assert len(bid)==40
for f in ['once.sh','capture.sh','submit.sh','probe.sh']:
 s=P('round128-'+f).read_text().replace('round128','round129').replace('r128-once','r129-once').replace('round127.sha256','round129.sha256').replace('round127-build-dir','round129-build-dir').replace(P('round127.sha256').read_text().split()[0],sha).replace('00b74a8ec697c3dc5b7d185bc79a29b06fe18bcc',bid)
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != d2bf962b-68f1-4ea5-875a-81eefb4fee40\n',1)
 if f=='once.sh':
  s=s.replace('prime_wide_mqd=1','prime_wide_mqd=1 prime_pair129=1')
  assert sha in s and 'prime_pair129=1' in s
 if f=='submit.sh':
  s=s.replace('for target in', 'test "$(cat /sys/module/amdgpu/parameters/prime_pair129)" = Y\nfor target in').replace('((target<=241))','((target>=42 && target<=241))').replace('    if test "$rc"', '    python3 -I round129-pair.py "$out" "$target"\n    if test "$rc"')
  assert bid in s
 if f=='probe.sh':
  s=s.split('# SE1')[0]+'# Matched empty WGP0 and WGP1 controls, then checked scalar reports.\nsudo bash "$PWD/round129-submit.sh" 62 64 144 124\n'
 P('round129-'+f).write_text(s)
