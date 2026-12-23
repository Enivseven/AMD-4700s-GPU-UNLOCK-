"""Resolve static Cyan driver table references from an offline donor ELF."""
import subprocess,re,struct,csv
from pathlib import Path
p,=Path('logs/ssd-evidence').glob('*.ko')
def run(*a):return subprocess.check_output([*a,str(p)],text=True)
syms={int(a,16):n for a,n in re.findall(r'^([0-9a-f]+) r (\w+_BASE)$',run('nm'),re.M)}
sec=run('readelf','-SW')
vma,offset=[int(x,16) for x in re.search(r'\.rodata\s+PROGBITS\s+(\w+)\s+(\w+)',sec).groups()]
b=p.read_bytes()
code=run('objdump','-dr','--start-address=0x106c80','--stop-address=0x106ec3')
assert '<cyan_skillfish_reg_base_init>:' in code and 'add    $0x14,%rdx' in code
tables={}
for rel in re.findall(r'R_X86_64_32S\s+\.rodata\+0x(\w+)',code):
 k=int(rel,16)
 name=syms.get(k+vma,'unknown')
 vals=struct.unpack_from('<5I',b,offset+k)
 tables[name]=vals
 print(rel,hex(k+vma),name,*map(hex,vals))
with open('logs/live-bc250-2026-11-27/ip-discovery-sysfs.tsv') as f:
 live={int(r['hw_id']):[int(x,16) for x in r['bases'].split(',')] for r in csv.DictReader(f,delimiter='\t') if r['instance']=='0'}
for i,n,base in [(11,'GC_BASE',0x1260),(34,'MMHUB_BASE',0x1a000)]:
 assert tables[n][0]==base==live[i][0]
 print(n,'BC discovery',*map(hex,live[i]))
