from pathlib import Path
import struct,json,re
d=next(Path('extracted/atom-embedded').glob('Robin5*')).read_bytes()
w=lambda p:int.from_bytes(d[p:p+2],'little')
m=w(w(72)+30)
slots={i:w(m+4+i*2) for i in range((w(m)-4)//2)}
for i in range(len(d)-1):
    if 0xcc45<=w(i)<=0xcc49:
        print('raw hit',hex(i),hex(w(i)),[(hex(k),hex(i-v)) for k,v in slots.items() if v and v<=i<v+w(v)],d[i-5:i+6].hex())
s=Path('sources/gc_10_1_0_sh_mask.h').read_text()
o=Path('sources/gc_10_1_0_offset.h').read_text()
fw=Path(json.loads(Path('logs/xtensa/bc250-smu0587-queues.json').read_text())['file']).read_bytes()
lit=lambda p:struct.unpack_from('<I',fw,p)[0]
for off,field,mask in [(0x3cc,'CMDCREDITS1__POOL_CREDITS_RECEIVED',0x17fb8),(0x3d4,'DATACREDITS1__POOL_CREDITS_RECEIVED',0x17fb8),(0x3d8,'MISCCREDITS__PRB_RSP_CREDITS_RECEIVED',0x172a8)]:
    name='GCEA_SDP_BACKDOOR_'+field
    idx=int(re.search(r'#define mm'+name.split('__')[0]+r'\s+(0x\w+)',o)[1],16)
    assert lit(0x17550)+off==0x1100000+4*(0x1260+idx)
    assert lit(mask)==int(re.search(r'#define '+name+r'_MASK\s+(0x[0-9A-Fa-f]+)',s)[1],16)
    print(hex(lit(0x17550)+off),name,hex(lit(mask)))
