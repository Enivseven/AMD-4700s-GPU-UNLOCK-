"""Offline cross-check of selected SSD captures with two BC discovery profiles."""
from pathlib import Path
import runpy,re,json,collections
p=Path('logs/ssd-evidence')
parse=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse']
bases=[]
for f in sorted(p.glob('bc250*ipd.bin')):
 d=parse(f)
 assert d['binary']['checksum_ok']
 gc,=[x for x in d['ips'] if x['name']=='GC']
 bases.append([int(x,0) for x in gc['bases']])
 print(f.name,gc['bases'])
assert len(bases)==2 and bases[0]==bases[1]
regs={k:int(v,0) for k,v in re.findall(r'^#define mm(\w+)\s+(0x[\da-fA-F]+|\d+)\s*$',Path('sources/gc_10_1_0_offset.h').read_text(),re.M)}
captures={}
for f in p.glob('*.trace'):
 captures[f.name]=[(4*int(i,16),int(v,16)) for i,v in re.findall(r'amdgpu_device_rreg: 0x13fd, (0x\w+), (0x\w+)',f.read_text())]
captures['probe']=[(int(i,16),int(v,16)) for i,v in re.findall(r'BAR5\[(0x\w+)\]=(0x\w+)',(p/'c03-post-preparation-driver-probe.txt').read_text())]
captures['paired']=[(int(i,16),int(v,16)) for i,v in json.loads((p/'paired-mmhub-gfxhub-fb-readonly.json').read_text())['0x13fd'].items()]
captures['combined']=[(int(i,16),int(v,16)) for e in map(json.loads,(p/'combined-c03-gate-run.jsonl').read_text().splitlines()) for i,v in e.get('values',{}).items()]
for k in sorted(captures):print(k,len(captures[k]),'observations')
seen=collections.Counter()
for name in 'CC_GC_SHADER_ARRAY_CONFIG GC_USER_SHADER_ARRAY_CONFIG GRBM_STATUS2 GRBM_STATUS3 GCMC_VM_FB_OFFSET GCMC_VM_FB_LOCATION_BASE GCMC_VM_FB_LOCATION_TOP RLC_SMU_SAFE_MODE RLC_PG_CNTL RLC_MAX_PG_WGP RLC_GFX_RM_CNTL RLC_HYP_SEMAPHORE_2 RLC_GTS_OFFSET_LSB RLC_GTS_OFFSET_MSB'.split():
 b=regs[name+'_BASE_IDX'];offset=4*(bases[0][b]+regs[name])
 vals=[v for rows in captures.values() for a,v in rows if a==offset]
 seen[b]+=len(vals)
 print(name,b,hex(offset),len(vals),dict(collections.Counter(map(hex,vals))))
print('selected observations by base',dict(seen))
for b in (0,1):
 group={4*(bases[0][b]+regs[k[:-9]]) for k,v in regs.items() if k.endswith('_BASE_IDX') and v==b and k[:-9] in regs}
 hits={a for rows in captures.values() for a,v in rows if a in group}
 print('all named GC offsets',b,len(group),'matched',sorted(map(hex,hits)))
