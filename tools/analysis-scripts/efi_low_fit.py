"""Offline placement bound from EFI photo 498ac941 and archived Fedora RPM."""
import subprocess,hashlib,struct
from pathlib import Path
rpm,=Path('sources').glob('kernel-core-6.19.10-300.fc44*.rpm')
data=subprocess.check_output(['rpm2cpio',rpm])
kernel=subprocess.check_output(['cpio','-i','--quiet','--to-stdout','*/vmlinuz'],input=data)
assert hashlib.sha256(kernel).hexdigest()=='4b37e4e542a62c580c751787848be6c99e6f908f6712c8c6da85516b8d541de2'
size=struct.unpack_from('<I',kernel,0x260)[0]
align=struct.unpack_from('<I',kernel,0x230)[0]
print('kernel',size,'alignment',align)
# Page numbers, exclusive ends. Three isolated pages alternate with loader pages.
free=[(0,0xa0),(0x100,0x1000),(0x1020,0x4000),(0x4001,0x58e9),
      (0x58f1,0x58f2),(0x58f4,0x58f5),(0x58f7,0x58f8),(0xaf90,0xb319)]
assert sum(b-a for a,b in free)==3690228-0x37f300
print('free pages',sum(b-a for a,b in free))
# Upper bound including all intervening allocations up to the large BS data row.
for case,rows in [('photo',free),('release loader',free[:3]+[(0x4001,0x5a01),free[-1]]),
                  ('also release following BS data',free[:3]+[(0x4001,0x9e02),free[-1]])]:
    best=max((b*4096-((a*4096+align-1)//align)*align,a,b) for a,b in rows)
    print(case,hex(best[1]*4096),hex(best[2]*4096),'aligned bytes',best[0],'margin',best[0]-size)
