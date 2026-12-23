"""Cross-check FE addresses against independent group geometry."""
from pathlib import Path
import json,struct
p=Path('logs/xtensa')
for line in (p/'fe-clock-targets.txt').read_text().splitlines():
 if ' writes ' not in line:continue
 name=line.split()[0]
 d=(Path('extracted/smu/comparison/robin3.body.bin') if name=='Robin3' else Path(json.loads((p/(name+'.json')).read_text())['file'])).read_bytes()
 start=d.index(struct.pack('<I',0x5b114))-0x254
 targets={int(x,16) for x in line.split(' writes ')[1].split()}
 targets.add(int(line.split(' reads ')[1].split()[0],16))
 predicted=[]
 for i in range(8):
  row=struct.unpack_from('<18I',d,start+72*i)
  status=0x1100000+row[2]+row[13]
  candidate=status+16
  assert candidate==0x1100000+row[2]+row[16]-0x2c
  predicted.append(candidate)
  print(name,i,hex(status),hex(candidate),candidate in targets)
 assert set(predicted)-targets==({0x115f974} if name.startswith(('board','c0')) else set())
 assert not targets-set(predicted)
