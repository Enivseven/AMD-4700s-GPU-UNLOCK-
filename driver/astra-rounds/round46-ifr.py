"""Generate English IFR from temporary copies of the matched modules."""
from pathlib import Path
import subprocess,csv,tempfile
b=Path(__file__).parent
(b/'round46-ifr').mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as t:
 for row in csv.DictReader((b/'round46-bodies.tsv').open(),delimiter='\t'):
  if row['module'] not in ['Setup','CbsSetupDxe']:continue
  p=Path(t)/(row['image']+'-'+row['module']+'.bin')
  p.write_bytes(Path(row['path']).read_bytes())
  subprocess.run([str(Path('tools/ifrextractor-target/release/ifrextractor').resolve()),str(p),'all'],cwd=t,capture_output=True,check=True)
  f,=Path(t).glob(p.name+'.*.en-US.uefi.ifr.txt')
  (b/'round46-ifr'/f.name).write_bytes(f.read_bytes())
