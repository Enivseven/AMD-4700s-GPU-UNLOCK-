"""Cross-check queue 0 in three archived PMFW images against the Linux message map."""
import re,struct,hashlib,csv,runpy,tempfile
from pathlib import Path
out=Path(__file__).parent
d=Path('research-artifacts/cyan-ipd-13fd-cyan2-profile/compile-check/source/drivers/gpu/drm/amd/pm/swsmu')
header=(d/'inc/pmfw_if/smu_v11_8_ppsmc.h').read_text()
mapping=(d/'smu11/cyan_skillfish_ppt.c').read_text()
msgs=re.findall(r'#define PPSMC_MSG_(\w+)\s+(0x\w+)',header)
mapped=set(re.findall(r'MSG_MAP\(\w+,\s*PPSMC_MSG_(\w+),',mapping))
assert len(mapped)==11 and mapped<=dict(msgs).keys()
parse=runpy.run_path('scripts/parse-smu-queues.py')['parse']
firmware={}
for label,pat,table in [('C03','4700s-c03--C03.fd',0x7a44),('P3','bc250-3-00-bin*',0x7a8c),('P5','bc250-5-00-bin*',0x7a94)]:
    path,=Path('extracted/psp').glob(pat+'/SMU_OFFCHIP_FW~0x8*')
    data=path.read_bytes()[256:-256]
    assert len(data)==262144
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'body'
        f.write_bytes(data)
        q=parse(f,table)['queues'][0]
    assert q['queue_start']==0x706c
    print(label,hex(table),len(q['entries']),hashlib.sha256(data).hexdigest())
    vals={}
    for e in q['entries']:
        i=e['message_id']
        offset=0x706c+i*8
        assert offset==e['entry_offset']+4
        fn,=struct.unpack_from('<I',data,offset)
        vals[i]=('null' if fn==0 else ('entry' if e['handler_entry_valid'] else 'unclassified')+f'@{fn:#x}')
    firmware[label]=vals
with (out/'round57-queues.tsv').open('w') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['header_name','id','linux_map','Q0_word',*firmware])
    for name,value in msgs:
        i=int(value,16)
        w.writerow([name,hex(i),int(name in mapped),hex(0x706c+8*i),*(v.get(i,'outside') for v in firmware.values())])
