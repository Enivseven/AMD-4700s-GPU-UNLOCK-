from donor_wc_replay import *
import re,runpy
parse=runpy.run_path('scripts/parse-amd-ip-discovery.py')['parse']
asm=obj('-dr','--start-address=0x11b2e0','--stop-address=0x11b4bd')
Path('disassembly/donor-hub-selection.asm').write_text(asm)
syms={n:int(x,16) for x,n in re.findall(r'^(\w+)\s+g\s+O .rodata\s+\w+ ((?:gfx|mm)hub_v2_\d_funcs)$',obj('-t'),re.M)}
assert len(syms)==4
for a,n in re.findall(r'(\w+): R_X86_64_32S\s+(\w+hub_v2_\d_funcs)',asm):
 u.mem_write(int(a,16),struct.pack('<I',syms[n]))
def select(gc,mm):
 put(dev+0x56468,gc);put(dev+0x56bf8,mm)
 u.reg_write(UC_X86_REG_RAX,dev);run(0x11b2ed,0x11b37b)
 return [next(n for n,v in syms.items() if v==int.from_bytes(u.mem_read(dev+a,8),'little')) for a in (0x16680,0x16670)]
for path in sorted(Path('logs/ssd-evidence').glob('bc250-*-ipd.bin')):
 p=parse(path)
 assert p['binary']['checksum_ok']
 v={i['name']:i['version'] for i in p['ips'] if i['instance']==0}
 args=[int.from_bytes(bytes(map(int,v[k].split('.')))+b'\0','big') for k in ('GC','MMHUB')]
 result=select(*args)
 print(path,v['GC'],v['MMHUB'],result)
 assert result==['gfxhub_v2_0_funcs','mmhub_v2_0_funcs']
assert select(0xa030400,0x2040100)==['gfxhub_v2_1_funcs','mmhub_v2_3_funcs']
