"""Offline ACPI, GOP and VFCT checks from the AMD research root."""
from pathlib import Path
import struct,hashlib,runpy,csv
out=Path(__file__).parent
live=(out/'round53-dsdt.aml').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(live) in (out/'round53-platform.txt').read_text()
assert live[:4]==b'DSDT' and not sum(live)%256
g=runpy.run_path('scripts/compare-gop-romid-maps.py')
rows=csv.DictReader(open('logs/live-bios/embedded-acpi-tables.tsv'),delimiter='\t')
for r in rows:
 name=r['image_tree']
 if r['signature']!='DSDT' or not name.startswith(('4700s-c03','live-4700s-stock','bc250-2-00-bin','bc250-3-00-bin','bc250-5-00-bin')):continue
 src,off=r['source_locations'].split(';')[0].rsplit(':',1)
 d=Path(src).read_bytes()[int(off,0):][:int(r['length'])]
 assert sha(d)==r['sha256']
 print(name,'DSDT length',len(d))
 if len(live)==len(d):
  diff=[i for i,(a,b) in enumerate(zip(d,live)) if a!=b]
  print('  changed bytes',len(diff),'of',len(d),'first offsets',list(map(hex,diff[:16])))
 base=Path('extracted/uefi')/name
 matches=[]
 for path in base.rglob('*'+g['GUID']+'*'):
  for f in path.rglob('body.bin'):
   data=f.read_bytes()
   if sha(data) in g['PAYLOADS']:matches.append(data)
 assert len(set(matches))==1,name
 data=matches[0]
 table=g['PAYLOADS'][sha(data)]['table_offset']
 ranges=g['parse_map'](data,table)
 print('  GOP',hex(table),[(hex(x),g['matching_tag'](ranges,x)) for x in (0x13fd,0x13fe,0x13ff)])
vf=Path('logs/live-bios/bc250-reference-vfct-dec08.bin').read_bytes()
assert vf[:4]==b'VFCT' and len(vf)==struct.unpack_from('<I',vf,4)[0] and not sum(vf)%256
off=struct.unpack_from('<I',vf,52)[0]
bus,dev,fn,vendor,did,sv,sd,rev,length=struct.unpack_from('<IIIHHHHII',vf,off)
rom=vf[off+28:off+28+length]
assert len(rom)==length and rom[:2]==b'\x55\xaa'
pcir=struct.unpack_from('<H',rom,24)[0]
assert rom[pcir:pcir+4]==b'PCIR'
print('BC VFCT',bus,dev,fn,hex(vendor),hex(did),'ROM length',length,'PCIR',hex(pcir),[hex(i) for i in struct.unpack_from('<HH',rom,pcir+4)],'ROM checksum residue',sum(rom)%256)
u16=lambda x:struct.unpack_from('<H',rom,x)[0]
atom=u16(0x48)
assert rom[atom+4:atom+8]==b'ATOM'
master=u16(atom+0x20)
info=u16(master+4+4*2)
assert rom[info+2:info+4]==bytes([3,1])
base=struct.unpack_from('<I',rom,info+0x18)[0]
print('ATOM',hex(atom),'master data',hex(master),'firmwareinfo',hex(info),'scratch7 BAR5',hex((base+7)*4))
assert (base+7)*4==0x14c
bc=dict(line.split() for line in (out/'round53-bc250.txt').read_text().splitlines()[1:])
assert int(bc['msg64'],16)&0x8000ffff==0x80000000
assert int(bc['scratch7'],16)&0x200
for row in (out/'round53-cold.txt').read_text().splitlines()[1:]:
 d=dict(item.split('=') for item in row.split()[1:])
 assert int(d['scratch7'],16)==0 and int(d['msg64'],16)==0xffffffff
