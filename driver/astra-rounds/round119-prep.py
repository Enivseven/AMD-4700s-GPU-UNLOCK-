from pathlib import Path as P
for f in ['once.sh','capture.sh','post.py','verify.py']:
 s=P('round118-'+f).read_text().replace('round118','round119').replace('r118-once','r119-once')
 if f=='once.sh':
  s=s.replace('round117','round118').replace('93e47a69687623b11844ade5374483f8d80e41e7','df73e0afeabcbf611496c693f9a013f4f9a69d5a').replace(P('round118.sha256').read_text().split()[0],'HASH_TO_SET').replace('result=-5','result=0').replace('shader118 ','shader119 ')
  i=s.index('test "$(echo "$events" |grep -c \'sched117')
  j=s.index('echo "$events" |grep -q \'kcq93 unmapped',i)
  s=s[:i]+"""test "$(echo "$events" |grep -c 'sched118 trial=')" = 4
echo "$events" |grep -q 'shader118 trial=4 valid=32768/32768 missing=0 inconsistent=0 guard_changes=0 outside=0 .*seq=6 check=0 wrong=0'
echo "$events" |grep -q 'sched118 .*credits=0 rc=0'
"""+s[j:]
 if f=='capture.sh':s=s.replace('sched118 ', 'vm119 |sched119 ').replace('shader118 ','shader119 ')
 if f=='verify.py':
  s=s.replace('{kind}118','{kind}119').replace('seq=1',"""assert 'vm119 released' in s and re.search(r'vm119 gart=0x[0-9a-f]+ va=0x40000000 pd=0x[0-9a-f]+ cpu=1 rc=0',s)
seq=1""").replace("    if f['verified']", """    assert 0<int(f['vmid'])<8
    if i==1: assert f['verified']=='1'
    if f['verified']""")
 P('round119-'+f).write_text(s)
