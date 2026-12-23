from pathlib import Path
import csv,re
root=Path(__file__).resolve().parent
folder=Path.home()/'ai-projects/amd-4700s-research/logs/live-bios'
def read(p,sep):
 with p.open() as f:return list(csv.DictReader(f,delimiter=sep))
old=read(folder/'slot22-umc-all-live.tsv','\t')
names=read(folder/'slot22-mmhub-230-check.tsv','\t')
views=read(root/'round30-decoder.csv',',')+read(root/'round24-decoder.csv',',')
s=next(root.glob('round31-2*.log')).read_text()
a=re.findall(r'inputs row=(\d+) src=(\w+)/(\w+) gc=(\w+)/(\w+) mm=(\w+)/(\w+)',s)
assert len(a)==len(old)==len(names)==16
with (root/'round31-transfer.csv').open('w') as f:
 out=csv.writer(f);out.writerow(['row','MMHUB_2_3_field','UMC_byte','GC_byte','MM_byte','live_UMC','live_GC','live_MM','BC250_GC','MM_default','differs'])
 for i,((n,*raw),o,k) in enumerate(zip(a,old,names)):
  u,src,g,gc,m,mm=[int(v,16) for v in raw]
  assert int(n)==i and [u,g,m]==[int(v,16) for v in list(o.values())[:3]]
  assert m==int(k['BAR_offset'],16)
  d=next(x for x in views if int(x.get('GC_dword',x.get('offset')),16)==g//4-0x1260)
  bc=int(d.get('BC250',d.get('bc250')),16)
  assert src==bc==int(o['4700s_source'],16)==int(o['bc250_source'],16)==int(o['bc250_dest2'],16)
  assert gc==int(d.get('4700S',d.get('4700s')),16)
  assert mm==int(k['default'],16)
  out.writerow([i,k['MMHUB_2_3_name'],*map(hex,[u,g,m,src,gc,mm,bc]),k['default'],int(src!=gc)])
print('16 source checks and reference comparisons passed')
