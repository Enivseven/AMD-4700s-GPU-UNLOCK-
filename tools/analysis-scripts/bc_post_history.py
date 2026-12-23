"""Read-only local kernel journal and installed module inspection."""
from pathlib import Path
import subprocess as sp,re,collections,sys,json
def cmd(*args):return sp.check_output(args,text=True,errors='replace')
base=Path('logs/xtensa')
if '--refresh' in sys.argv:
 lines=cmd('journalctl','_TRANSPORT=kernel','-g','GPU posting now|gpu post error|VRAM: 512M|^Linux version |Initialized amdgpu','--no-pager','-o','json','--output-fields=MESSAGE,_BOOT_ID')
 with (base/'bc-post-history.txt').open('w') as f:
  for line in lines.splitlines():
   r=json.loads(line);m=r['MESSAGE']
   print(r['_BOOT_ID'],m.split()[2] if m.startswith('Linux version') else m[:120],file=f)
boots=collections.defaultdict(list)
for row in (base/'bc-post-history.txt').read_text().splitlines():
 b,m=row.split(' ',1);boots[b].append(m)
counts=collections.Counter()
for b,ms in boots.items():
 kernel=next((m for m in ms if ' ' not in m),'unknown')
 counts[kernel,any('VRAM: 512M 0x000000F400000000 - 0x000000F41FFFFFFF' in m for m in ms),any('Initialized amdgpu' in m for m in ms),any('gpu posting now' in m.lower() or 'gpu post error' in m.lower() for m in ms)]+=1
print('kernel, expected window, initialized, POST marker or error, boot count')
for k,n in counts.items():print(*k,n)
k=cmd('modinfo','-n','amdgpu').strip()
ident=re.search('Build ID: (\\w+)',cmd('readelf','-n',k))[1]
assert Path('/sys/module/amdgpu/notes/.note.gnu.build-id').read_bytes()[16:].hex()==ident
print(k,ident)
asm=cmd('objdump','-dr','-j','.text','--start-address=0xb05601','--stop-address=0xb05644',k)
assert re.search(r'\[\s*2bfab0\]\s+GPU posting now',cmd('readelf','-p','.rodata',k))
assert re.search(r'^0000000000001c90 t amdgpu_device_asic_init$',cmd('nm',k),re.M)
assert re.search(r'amdgpu_device_need_post.*?je\s+b05644.*?rodata\+0x2bfab0.*?_dev_info.*?PC32\s+\.text\+0x1c8c',asm,re.S)
print(asm)
