"""Cross-check P5 link-state fields in the saved SMU and command 22."""
import struct,re
from pathlib import Path
d=next(Path('extracted/smu/body').glob('*0x8_0.58.7.1*')).read_bytes()
word=lambda i:struct.unpack_from('<I',d,i)[0]
op={int(a,16):s for a,n,s in (l.split('\t',2) for l in Path('logs/xtensa/bc250-smu0587-body.instructions.tsv').read_text().splitlines()[1:])}
h=Path('sources/gc_10_1_0_sh_mask.h').read_text()
o=Path('sources/gc_10_1_0_offset.h').read_text()
def field(name):return int(re.search(r'#define '+name+r'_MASK\s+(0x\w+)L',h)[1],16)
def addr(name):return 0x1100000+4*(0x1260+int(re.search(r'#define mm'+name+r'\s+(0x\w+)',o)[1],16))
assert word(0x17550)+0x208==addr('GCEA_MISC')
assert word(0x1755c)+0x208==addr('GRBM_STATUS2')
assert word(0x171e0)==field('GRBM_STATUS2__EA_LINK_BUSY')
assert word(0x17560)==field('GRBM_STATUS2__EA_BUSY')
assert (word(0x17554)^0xffffffff)==field('GCEA_MISC__LINKMGR_DYNAMIC_MODE')
assert word(0x171f8)==0x8000
assert word(0x17568)+0x1e8==addr('GCEA_SDP_CREDITS')
assert word(0x17550)+0x3d8==addr('GCEA_SDP_BACKDOOR_MISCCREDITS')
assert word(0x17550)+0x3ec==addr('GCEA_SDP_ENABLE')+4==0x1109dec
assert d[0x2013c:0x2013e]==bytes.fromhex('7cef') # MOVI.N signed -2
assert d[0x20144:0x20146]==bytes.fromhex('bc0c') and op[0x20144]=='beqz.n a12, 0x00020178'
assert d[0x2014c:0x20158]==bytes.fromhex('e223fbf0ee10c02000e263fb')
for pc in [0x200fb,0x20130,0x20139,0x20144,0x2014c,0x2014f,0x20155,0x20164,0x20175,0x20197,0x20215]:print(hex(pc),op[pc])
rom=next(Path('extracted/atom-embedded').glob('Robin5*.rom')).read_bytes()
def imm(pc,a):
 assert rom[pc:pc+4]==struct.pack('<BBH',1,5,a//4)
 return struct.unpack_from('<I',rom,pc+4)[0]
v=imm(0xa7e6,0xabe8)
assert imm(0xa7f6,0x9dec)==1
for unit,val in [('GCEA',v),('GUS',imm(0xaacd,0x330d0))]:
 for key in re.findall('#define ('+unit+r'_SDP_CREDITS__\w+)_MASK\s+',h):
  mask=field(key)
  print(key,(val&mask)//(mask&-mask))
x=0
for shift,mask,clear in [(16,255,0xffffff00),(8,word(0x1756c),word(0x17570)),(24,word(0x17574),word(0x17578))]:
 x=(x&clear)|(((v>>shift)&(63 if shift==24 else 127))*(mask&-mask)&mask)
x=(x&word(0x1757c))|word(0x17580)
print('conditional example',hex(v),hex(x))
assert x==0x083f3f3f
