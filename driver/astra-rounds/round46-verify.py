"""Read-only cross-checks of the archived inputs. Run after round46-inventory.py."""
from pathlib import Path
import struct,csv,json,hashlib,re
out=Path(__file__).parent
def read(n):
 return list(csv.DictReader((out/f'round46-{n}.tsv').open(),delimiter='\t'))
def u32(b,x):return struct.unpack_from('<I',b,x)[0]
def write(name,rows):
 with (out/f'round46-{name}.tsv').open('w') as f:csv.writer(f,delimiter='\t').writerows(rows)
dirs=[['image','dir','entry_offset','type','size','source','destination']]
summary=[['image','PMFW','type20','PCD','UMA_mode/MiB','SMU_low/high','callback_table_set_to_clear','callback_table_clear_to_set','feature6_disable','feature6_enable','Q0_0e','Q0_18','Q0_1e','Q2_05','GFX_form','questions']]
hashes=[['image','image_sha256','body_sha256','body_file']]
pcd=read('pcd')
bodies=read('bodies')
for k,q in zip(['C03','C06','C07','C0A','physical','BC250-P5'],['c03-smu046d','c06-smu04610','c07-smu04611','c0a-smu04612','live-smu046e','bc250-smu0587']):
 bc=k=='BC250-P5'
 wrapper=Path(next(r['path'] for r in read('psp') if r['image']==k and r['entry'].startswith('SMU_OFFCHIP_FW~')))
 stem=wrapper.parent.name
 path=Path('extracted/uefi')/('live-4700s-stock/stock.fd' if k=='physical' else stem+'.fd')
 img=path.read_bytes()
 assert len(img)==16777216
 types=[]
 for base,sz,tag in [(0x8e0000,16,b'$PSP'),(0xab0000,24,b'$BHD')]:
  assert img[base:base+4]==tag
  for i in range(u32(img,base+8)):
   x=base+16+i*sz
   typ,size,src=struct.unpack_from('<IIQ',img,x)
   typ &=255
   types.append(typ)
   dirs.append([k,tag.decode(),hex(x),hex(typ),hex(size),hex(src),hex(struct.unpack_from('<Q',img,x+16)[0]) if sz==24 else '-'])
   if typ==8:assert img[src&0xffffff:(src&0xffffff)+size]==wrapper.read_bytes()
   if typ==0x60:apcb=img[src&0xffffff:(src&0xffffff)+size]
 assert (0x20 in types)==bc
 j=json.load(open(f'logs/xtensa/{q}-queues.json'))
 fw=Path(j['file']).read_bytes()
 assert fw==wrapper.read_bytes()[256:256+len(fw)] and len(fw)==262144
 hashes.append([k,hashlib.sha256(img).hexdigest(),hashlib.sha256(fw).hexdigest(),j['file']])
 entries={(qu['queue_id'],e['message_id']):e for qu in j['queues'] for e in qu['entries']}
 pointers=[]
 for pair in [(0,14),(0,24),(0,30),(2,5)]:
  e=entries[pair];v=u32(fw,e['entry_offset']+4)
  assert v==(e['handler'] or 0)
  pointers.append(hex(v))
 # Derive from the state pointer loaded by the reconciler, not a saved TSV alignment.
 literal={'C03':0x172c4,'C06':0x172b4,'C07':0x172b4,'C0A':0x172dc,'physical':0x172b4,'BC250-P5':0x1739c}[k]
 listing=Path(f'logs/xtensa/{q}-body.instructions.tsv').read_text()
 assert f'l32r a11, 0x{literal:08x}' in listing
 start=u32(fw,literal)+0x10
 callbacks=[u32(fw,start+24+i*256) for i in range(2)]
 assert (callbacks[0]!=callbacks[1])==bc
 def exe(m):
  return Path(next(r['path'] for r in bodies if r['module']==m and r['image']==k and 'image' in r['section'])).read_bytes()
 low,high=(0xdd602c7d,1) if bc else (0x5d602c3d,5)
 assert struct.pack('<I',low) in exe('AmdNbioSmuV10Dxe')
 token=next(r for r in pcd if r['image']==k and r['token']==('0x82' if bc else '0x4b'))
 assert int(token['default'],0)==bc and token['width']=='1'
 form=next((out/'round46-ifr').glob(k+'-'+('CbsSetupDxe' if bc else 'Setup')+'.bin.*txt')).read_text()
 m=re.search(r'Form FormId: (0x\w+), Title: "GFX Configuration"\n(.*?)(?=^\tEnd\s*$)',form,re.M|re.S)
 assert m
 count=m[2].count('QuestionId:')
 assert bool(count)==bc
 summary.append([k,wrapper.name.split('_')[-1],0x20 in types,token['token']+'='+token['default'],str(apcb[0x460])+'/'+str(u32(apcb,0x461)),hex(low)+'/'+hex(high),hex(start),hex(start+256),*map(hex,callbacks),*pointers,m[1],count])
write('directory',dirs);write('summary',summary);write('hashes',hashes)
lits=[['image','distinct_L32R_locations','word','body_offset','L32R_sites']]
for k,q in zip(['C03','C06','C07','C0A','physical','BC250-P5'],['c03-smu046d','c06-smu04610','c07-smu04611','c0a-smu04612','live-smu046e','bc250-smu0587']):
 fw=Path(json.load(open(f'logs/xtensa/{q}-queues.json'))['file']).read_bytes()
 refs={}
 for line in Path(f'logs/xtensa/{q}-body.instructions.tsv').read_text().splitlines():
  m=re.match(r'([0-9a-f]+)\s+\d+\s+l32r a\d+, 0x([0-9a-f]+)$',line)
  if m:refs.setdefault(int(m[2],16),[]).append(m[1])
 for v in (0x0113ae00,0x0113b024,0x0113b10c,0x0113b150):
  hits=[x for x in range(0,len(fw)-3,4) if u32(fw,x)==v]
  for x in hits or [None]:lits.append([k,len(refs),hex(v),hex(x) if x!=None else '-',','.join(refs.get(x,[])) or '-'])
write('literals',lits)
