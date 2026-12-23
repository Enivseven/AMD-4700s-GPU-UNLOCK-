"""Cross-check clock descriptor bases with donor discovery and archived 13fd reads."""
from pathlib import Path
import runpy,struct,json,collections,re,contextlib,io
with contextlib.redirect_stdout(io.StringIO()):
 data=runpy.run_path('scripts/rlc_capture_coverage.py')
assert re.search(r'#define CLKB_HWID\s+47\b',Path('sources/soc15_hw_ip-linux-9437ee8b.h').read_text())
profiles=[]
for f in sorted(data['p'].glob('bc250*ipd.bin')):
 doc=data['parse'](f)
 assert doc['binary']['checksum_ok']
 clocks={4*int(x['bases'][0],0):(x['name'],x['instance'],x['version']) for x in doc['ips'] if x['hw_id'] in (6,47)}
 print(f.name,[(hex(a),v) for a,v in clocks.items()])
 profiles.append(clocks)
assert profiles[0]==profiles[1]
for q in sorted(Path('logs/xtensa').glob('*-queues.json')):
 d=Path(json.loads(q.read_text())['file']).read_bytes()
 base=d.index(struct.pack('<I',0x5b114))-0x254
 pages=[struct.unpack_from('<I',d,base+72*i+8)[0] for i in range(8)]
 assert clocks[pages[7]]==('CLKB',0,'11.0.1')
 print(q.stem,[(i,hex(a),clocks.get(a)) for i,a in enumerate(pages)])
for name,rows in data['captures'].items():
 print(name,len(rows),'direct reads')
 for a in pages+[0x5a000]:
  hits=collections.Counter((hex(k),hex(v)) for k,v in rows if a<=k<a+0x800)
  if hits:print(hex(a),sum(hits.values()),hits.most_common(10))
 assert rows
w=[int(x,16) for x in re.findall(r'amdgpu_device_wreg: 0x13fd, 0x00000000, (0x\w+)',(data['p']/'c03-stock-discovery-selectors.trace').read_text())]
print('index words',len(w),hex(min(w)),hex(max(w)),len(set(w)))
print('all rows',sum(map(len,data['captures'].values())),'distinct read offsets',len({k for rows in data['captures'].values() for k,v in rows}))
