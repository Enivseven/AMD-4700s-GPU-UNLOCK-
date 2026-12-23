"""Join simulated GOP omissions to the saved Linux module, without loading it."""
from pathlib import Path
import re,subprocess,hashlib,io,contextlib
from gop_compare_commands import run
from p5_snapshot_defaults import names,header
p,=Path('logs/ssd-evidence').glob('*.ko')
asm=subprocess.check_output(['objdump','-dr','--start-address=0x1190a0','--stop-address=0x119701',str(p)],text=True)
assert asm==Path('disassembly/cyan-donor-aperture.asm').read_text()
print('donor',hashlib.sha256(p.read_bytes()).hexdigest())
rows=Path('logs/xtensa/p5-snapshot.txt').read_text().splitlines()[1:]
allregs={int(l.split()[1],16)-0x1100000 for l in rows}
with contextlib.redirect_stdout(io.StringIO()):
 tr=run('4700s-c03',0x7cd4,0xe768,0xb998,0xba22,-1,0)[1]
gap=allregs-{r for w,r,v in tr if w}
assert len(gap)==11
n=names();defs=header('default')
driver=set()
for k in sorted(gap):
 name,=n[k+0x1100000]
 index=k//4-0x1260
 sites=re.findall(r'^\s*([0-9a-f]+):.*add +\$'+hex(index)+r',%esi$',asm,re.M)
 if sites:driver.add(k)
 print(hex(k),name,hex(defs[name+'_DEFAULT']),sites)
assert driver=={0xa608,0xa60c,0xa610,0xa61c}
for pc,fn in [('1191ae','w'),('1191fe','w'),('11924e','w'),('1194e0','r'),('119527','w')]:
 assert re.search(pc+r': R_X86_64_PLT32\s+amdgpu_device_'+fn+'reg',asm)
def literal(op):
 return int(re.search(r'^\s*1194\w\w:.*\b'+op+r' +\$(0x\w+),%edx$',asm,re.M)[1],16)
keep=literal('and');setbits=literal('or')
assert keep==0xffffc7df and setbits==0x1859
for x in [0,defs['mmGCMC_VM_MX_L1_TLB_CNTL_DEFAULT'],0xffffffff]:
 print('modeled TLB',hex(x),hex((x&keep)|setbits))
print('preserved mask',hex(keep&~setbits))
