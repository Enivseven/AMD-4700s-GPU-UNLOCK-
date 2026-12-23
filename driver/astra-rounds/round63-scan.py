"""Look for command fragments even in payloads lacking an option-ROM header."""
import struct,re,csv,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent
root=Path.home()/'ai-projects/amd-4700s-research/extracted'
ue=root/'uefi'
rom,=(root/'atom').glob('bc250-3-00-bin*.rom')
rom=rom.read_bytes()
patterns={name:rom[a:z] for name,a,z in [('root-test',0xa533,0xa542),('root-calls',0xa545,0xa54f),('memory-query',0xa67c,0xa688),('aperture',0xa6d5,0xa6ea),('local-span',0xa7be,0xa7cc),('ea-write',0xa7f6,0xa7fe),('gus',0xaab5,0xaac5),('fb-enable',0xa57e,0xa583)]}
patterns.update({'IPDS':b'IPDS','discovery':struct.pack('<I',0x28211407),'ea-address':bytes.fromhex('ec9d1001'),'ea-config':bytes.fromhex('f0bfe80d'),'ea-burst':bytes.fromhex('07160820')})
pat=re.compile(b'|'.join(map(re.escape,patterns.values())))
names={v:k for k,v in patterns.items()}
groups={p.stem:[p] for p in sorted(ue.glob('4700s-*.fd'))}
groups['stock']=[ue/'live-4700s-stock/stock.fd']
groups['P3']=[next(ue.glob('bc250-3-00-bin*.fd'))]
for files in groups.values():
    files.extend(sorted(Path(str(files[0])+'.dump').rglob('body.bin')))
    assert len(files)>100
for name in ['4700s-c0a','bc250-p5']:
    groups[name+'-expanded']=[p for p in (root/'psp-uncompressed'/name).rglob('*') if p.is_file()]
groups['ABL']=[p for p in (root/'psp/abl-all-full').rglob('*.bin')]
groups['SMU']=list((root/'smu/body').glob('*.bin'))
with (out/'round63-hits.tsv').open('w') as f:
    w=csv.writer(f,delimiter='\t')
    w.writerow(['group','marker','offset','path','sha256'])
    for group,files in groups.items():
        seen=set();hits=set()
        for p in files:
            data=p.read_bytes()
            digest=hashlib.sha256(data).hexdigest()
            if digest in seen:continue
            seen.add(digest)
            for m in pat.finditer(data):
                tag=names[m.group()]
                w.writerow([group,tag,hex(m.start()),p.relative_to(root),digest])
                hits.add(tag)
        print(group,len(files),len(seen),','.join(sorted(hits)) or 'none',flush=True)
        if group=='P3': assert set(list(patterns)[:8])<=hits
