"""Look for contiguous mapping fragments in archived images and extracted bodies."""
from pathlib import Path
import struct,hashlib,collections
rows=[tuple(int(x,16) for x in l.split()[:3]) for l in Path('logs/xtensa/atom16-copies.txt').read_text().splitlines()[1:]]
assert len(rows)==16
patterns={}
for col in (1,2):
    for mult in (1,4):
        for relative in (False,True):
            for reverse in (False,True):
                seq=[]
                for r in rows:
                    pair=[mult*(r[k]-([0x14000,0x1260,0x1a000][k] if relative else 0)) for k in (0,col)]
                    seq.append(struct.pack('<II',*pair[::(-1 if reverse else 1)]))
                for i in range(15):
                    patterns[seq[i]+seq[i+1]]=(col,mult,relative,reverse,i)
def inputs():
    yield Path('recovery-dec06/board-stock.bin')
    yield from Path('recovery-dec06/board-stock.bin.dump').rglob('body.bin')
    for root in ('uefi','psp','psp-uncompressed','modules','atom-embedded','smu/body'):
        for f in (Path('extracted')/root).rglob('*'):
            if root=='uefi' and f.name!='body.bin' and f.suffix!='.fd':continue
            if f.suffix not in ('.csv','.txt','.json') and f.is_file():yield f
cache={}
counts=collections.Counter()
with open('logs/xtensa/mapping-pairs-manifest.tsv','w') as out:
    print('sha256','pair_windows','path',sep='\t',file=out)
    for f in inputs():
        if f.stat().st_size<16:continue
        d=f.read_bytes()
        h=hashlib.sha256(d).hexdigest()
        if h not in cache:
            hits=[]
            hits=[(v,d.find(k)) for k,v in patterns.items() if k in d]
            cache[h]=hits
            if hits:print('match',len(hits),hits[0],h,str(f),flush=True)
        print(h,len(cache[h]),f,sep='\t',file=out)
        counts[f.parts[1] if f.parts[0]=='extracted' else 'board']+=1
print('files',counts,'unique',len(cache),'patterns',len(patterns))
