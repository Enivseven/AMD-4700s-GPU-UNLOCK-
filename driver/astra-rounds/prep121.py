from pathlib import Path as P
for f in ['once.sh','capture.sh','post.py','verify.py']:
 s=P('round120-'+f).read_text().replace('round120','round121').replace('r120-once','r121-once')
 if f=='once.sh':
  s=s.replace('round119','round120').replace('d632883e3726809715470f71278acffb5b58d9f6','24c966ac2c4f43ac2aa31b819f66e1eb45b1de7e').replace(P('round120.sha256').read_text().split()[0],'HASH_TO_SET').replace('result=-110','result=-5').replace('rc=-110','rc=-5').replace('completed=2 status=-110','completed=3 status=1 mapping=2 verified=1 vmid=7').replace('|sched120 ','|page fault')
 P('round121-'+f).write_text(s)
