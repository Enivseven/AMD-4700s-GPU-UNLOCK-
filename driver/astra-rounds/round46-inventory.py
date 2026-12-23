"""Run from amd-4700s-research. Only writes tables next to this script."""
import csv,hashlib,runpy,struct,re
from pathlib import Path
out=Path(__file__).parent
ue=Path('extracted/uefi')
pcd=runpy.run_path('scripts/decode-ami-pcd-db.py')['load']
names='PcdPeim PcdDxe AmdNbioBaseARIPei AmdNbioGfxARIPei AmdNbioGfxARIDxe AmdNbioPcieARIPei AmdNbioSmuV10Dxe AmdNbioSmuV10Pei AmdMemoryHobInfoPeim AmdPspPeiV2 AmdGopDriver AmdGopDriverDxe CbsSetupDxe Setup'.split()
def dirs(p):
 for x in p.iterdir():
  if not x.name[0].isdigit() or ' ' not in x.name:continue
  label=x.name.split(' ',1)[1]
  if label in names:yield label,x
  if len(label)==36 or 'section' in label.lower() or 'volume' in label.lower():yield from dirs(x)
images={x:'4700s-'+x.lower()+'--'+x for x in ['C03','C06','C07','C0A']}
images['physical']='live-4700s-stock'
images['BC250-P5']=next(ue.glob('bc250-5-00-bin*.fd.dump')).name[:-8]
tables={'bodies':[['image','module','section','bytes','sha256','path']],'pcd':[['image','token','phase','entry_offset','entry','value_offset','width','default','storage']],'psp':[['image','entry','length','sha256','path']]}
def record(k,path,mod):
 data=path.read_bytes()
 tables['bodies'].append([k,mod,path.parent.name,len(data),hashlib.sha256(data).hexdigest(),str(path)])
for k,stem in images.items():
 root=ue/(stem+'.fd.dump') if k!='physical' else ue/stem/'stock.fd.dump'
 mods=dict(dirs(root))
 print(k,sorted(mods),flush=True)
 dbs=[]
 for mod,path in mods.items():
  for sec in path.glob('*/body.bin'):
   if mod in ['PcdPeim','PcdDxe'] and 'Raw section' in sec.parent.name: record(k,sec,mod)
   if 'image section' in sec.parent.name:record(k,sec,mod)
 for mod in ['PcdPeim','PcdDxe']:
  dbs.append(pcd(next(mods[mod].glob('* Raw section/body.bin'))))
 for t in ([0x82,0xe6,0x152,0x106] if k=='BC250-P5' else [0x4b,0x4c,0x11f,0x120,0x121]):
  i=int(t>dbs[0][4]);db=dbs[i];idx=t-1-i*dbs[0][4]
  assert 0<=idx<db[4]
  off=db[3]+4*idx;ent=struct.unpack_from('<I',db[0],off)[0];v=ent&0xfffff;size=(ent>>24)&15
  if ent>>28 or size not in [1,2,4,8]:continue
  assert v+size<=db[1]+db[2]
  val=int.from_bytes(db[0][v:min(v+size,db[1])],'little')
  tables['pcd'].append([k,hex(t),['PEI','DXE'][i],hex(off),hex(ent),hex(v),size,hex(val),'init' if v+size<=db[1] else 'zero tail'])
 for p in sorted((Path('extracted/psp')/stem).iterdir()):
  if p.is_file() and p.name.startswith(('SMU','ABL','APOB','APCB','HARDWARE_IP_CONFIG','DRIVER_ENTRIES','PSP_FW_TRUSTED_OS')):
   tables['psp'].append([k,p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),str(p)])
for key,t in tables.items():
 with (out/('round46-'+key+'.tsv')).open('w') as f:csv.writer(f,delimiter='\t').writerows(t)
