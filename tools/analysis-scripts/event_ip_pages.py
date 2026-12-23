"""Cross-reference P5 record indices against actual IPDS segment bases."""
from pathlib import Path
import struct,runpy,json,re
parse=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse']
d=Path(json.loads(Path('logs/xtensa/bc250-smu0587-queues.json').read_text())['file']).read_bytes()
groups={}
for group,ptr,n in [('seven',0x1751c,7),('six',0x17524,6),('single',0x17520,1)]:
 a=struct.unpack_from('<I',d,ptr)[0]
 groups[group]=list(d[a:a+3*n:3])
 print(group,*map(hex,groups[group]))
ids={int(v):k for k,v in re.findall(r'#define\s+(\w+)_HWID\s+(\d+)',Path('sources/soc15_hw_ip-linux-9437ee8b.h').read_text())}
for path in [*sorted(Path('logs/ssd-evidence').glob('bc250-*-ipd.bin')),Path('extracted/van-gogh/body/exact-type20.ps1.body.bin')]:
 p=parse(path);raw=path.read_bytes()
 assert p['binary']['checksum_ok'] and p['binary']['tables'][0]['checksum_ok']
 print(path)
 for i in sorted(set(sum(groups.values(),[]))):
  key=0x2400000+i*0x400
  hits=[]
  for ip in p['ips']:
   for j,s in enumerate(ip['bases']):
    if int(s,16)!=key:continue
    off=ip['offset']+8+j*4
    assert struct.unpack_from('<I',raw,off)[0]==key
    hits.append(f"{ids.get(ip['hw_id'],ip['name'])}[{ip['instance']}]@{off:#x}/harvest={ip['harvest']}")
  print(hex(i),hex(key),*hits)
  if path.name.startswith('bc250'):assert hits
