"""Cross-check raw discovery payloads, local decode and compiled-tree fallback."""
import hashlib,json,re,struct,subprocess,tempfile
from pathlib import Path
b=Path(__file__).resolve().parent
r=Path.home()/'ai-projects/amd-4700s-research'
d=Path((b/'round61-build-dir.txt').read_text().strip())/'amd'
fw=Path('/lib/firmware/amdgpu/ip_discovery.bin')
raw=fw.read_bytes()
assert len(raw)==1104 and raw[:4]==bytes.fromhex('07 14 21 28')
assert struct.unpack_from('<H',raw,10)[0]==1100 and raw[1100:]==bytes(4)
print('Installed',hashlib.sha256(raw).hexdigest())
for v in [2,3,5]:
    p,=(r/'extracted/psp').glob(f'bc250-{v}-00-bin*/*0x20_*')
    assert p.read_bytes()[256:256+len(raw)]==raw
    print(f'P{v} type 0x20 +0x100 matches all 1104 bytes')
p,=(r/'extracted/uefi').glob('bc250-3-00-bin*.fd')
assert p.read_bytes()[0x981a00:0x981a00+len(raw)]==raw
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'ip.json'
    subprocess.run(['python3',str(r/'scripts/parse-amd-ip-discovery.py'),str(fw),'--json',str(path)],check=True,stdout=subprocess.DEVNULL)
    j=json.loads(path.read_text())
assert len(j['ips'])==38 and j['binary']['checksum_ok']
assert j['ips']==json.loads((b/'round49-ipd.json').read_text())['ips']
src=(d/'amdgpu/amdgpu_discovery.c').read_text().split('cyan_skillfish_reg_base_init(adev);',1)[1].split('break;',1)[0]
h=(d/'include/cyan_skillfish_ip_offset.h').read_text()
init=(d/'amdgpu/cyan_skillfish_reg_init.c').read_text()
for name,alias,n in [('GC','GC',2),('MP0','MP0',1),('MP1','MP1',1),('MMHUB','MMHUB',1),('HDP','HDP',1),('NBIO','NBIF',3),('ATHUB','ATHUB',1),('OSSSYS','OSSSYS',1),('DF','DF',1),('SDMA0','SDMA0',2)]:
    row,=[i for i in j['ips'] if i['name']==alias and i['instance']==0]
    prefix='GC' if name=='SDMA0' else name
    assert re.search(rf'reg_offset\[{name}_HWIP\].*\b{prefix}_BASE\.instance',init)
    version=re.search(rf'\[{name}_HWIP\]\[0\] = IP_VERSION\((.*?)\)',src)[1].replace(', ','.')
    assert version==row['version']
    for i in range(n):
        base=int(re.search(rf'#define {prefix}_BASE__INST0_SEG{i}\s+(\w+)',h)[1],0)
        assert base==int(row['bases'][i],0),name
    print(name,version,*row['bases'][:n])
