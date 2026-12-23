"""Decode linked NVAR boot options in the archived primary variable store."""
from pathlib import Path
import struct,re,uuid
for file in ('read1.bin','AFTER.ROM','NOW1.ROM','NOW2.ROM'):
    d=(Path('recovery-dec06')/file).read_bytes()[:131072]
    guid=uuid.UUID('8be4df61-93ca-11d2-aa0d-00e098032b8c').bytes_le
    assert d[0x20000-7*16:0x20000-6*16]==guid
    print(file,'global GUID occurrences',[hex(m.start()) for m in re.finditer(re.escape(guid),d)])
    records={}
    for m in re.finditer(rb'NVAR.....\x83\x06(Boot(?:Order|Next|[0-9A-F]{4}))\0',d,re.S):
        key=m[1].decode()
        i=m.start()
        while True:
            assert d[i:i+4]==b'NVAR'
            n=int.from_bytes(d[i+6:i+9],'little')
            if n==0xffffff:break
            assert n>0
            i+=n
            assert d[i+9]==0x88
        assert key not in records
        records[key]=(i,d[m.end() if i==m.start() else i+10:i+int.from_bytes(d[i+4:i+6],'little')])
    print('order offset',hex(records['BootOrder'][0]),'BootNext',records.get('BootNext'))
    for num, in struct.iter_unpack('<H',records['BootOrder'][1]):
        i,b=records[f'Boot{num:04X}']
        attrs,length=struct.unpack_from('<IH',b)
        name=b[6:].decode('utf-16le',errors='replace').split(chr(0))[0]
        start=8+len(name)*2
        path=b[start:start+length]
        assert path.endswith(bytes.fromhex('7fff0400'))
        print(num,hex(i),attrs&1,name)
        pos=0
        while pos<len(path):
            kind,sub,n=struct.unpack_from('<BBH',path,pos)
            assert 4<=n<=len(path)-pos
            body=path[pos+4:pos+n]
            pos+=n
            if (kind,sub)==(4,1):
                part,lba,count,sig,scheme,fmt=struct.unpack('<IQQ16sBB',body)
                identity=str(uuid.UUID(bytes_le=sig)) if fmt==2 else hex(int.from_bytes(sig[:4],'little'))
                print('  HD',part,lba,count,identity)
            elif (kind,sub)==(4,4):
                print('  file',body.decode('utf-16le').rstrip(chr(0)))
            elif (kind,sub)==(1,4):
                print('  vendor',uuid.UUID(bytes_le=body[:16]))
        if file=='read1.bin' and num==4:
            first_hd=path[:42]
            old={}
        if file=='read1.bin':
            old[num]=path
            if num==1:assert path[:42]==first_hd
        elif file=='AFTER.ROM':assert path==old[num]
        elif num in (1,3):
            assert path[24:]==old[num] and path[:24]==old[0][:24]
        elif num==4:
            assert bytes.fromhex('ebff121b') in path
