from pathlib import Path as P
for name in ['capture','once','submit','probe']:
 s=P('round129-'+name+'.sh').read_text().replace('round129','round130').replace('r129-once','r130-once')
 for suffix in ['.sha256','-build-dir.txt','-pair.py']:
  s=s.replace('round130'+suffix,'round129'+suffix)
 s=s.replace('set -eu\n','set -eu\ntest "$(cat /proc/sys/kernel/random/boot_id)" != 62f357cd-2fcc-44bd-8ab8-c29ec29f471b\n',1)
 if name=='submit':
  s=s.replace('for target in "$@"; do','batch=0\nfor target in "$@"; do').replace('((target>=42 && target<=241))','((target==0 || (target>=42 && target<=241)))')
  s=s.replace('    test ! -e "$out"', '''    if ((target==0)); then
        batch=$((batch+1))
        out=round130-batch-$batch.log
    fi
    test ! -e "$out"''')
  s=s.replace('    python3 -I round129-pair.py "$out" "$target"','    if ((target>=42)); then python3 -I round129-pair.py "$out" "$target"; fi')
  s=s.replace('    python3 -I round127-check.py "$out" "$target"','''    python3 -I round127-check.py "$out" "$target"
    if ((target==0)); then python3 -I round130-chain.py "$batch"; fi''')
 if name=='probe':
  s=s.split('# Matched')[0]+'''# 24 checked baseline repetitions, paired control, WGP2 empty and scalar reports.
batches=()
for ((i=0;i<24;i++)); do batches+=(0); done
sudo bash "$PWD/round130-submit.sh" "${batches[@]}" 62 66 146 126
'''
 P('round130-'+name+'.sh').write_text(s)
