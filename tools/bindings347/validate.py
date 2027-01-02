"""Offline comparison for the paired, padded 320x240 startup only."""
from pathlib import Path
import sys

def expected():
    yield 'DESC346 draw 0 3 1 0 0'
    remaining = 262144
    for i, count in enumerate([6, 6, 1536, 1536, 120, 6, 6, 78, 3]):
        if i < 8:
            if count * 24 > remaining:
                raise ValueError('vertex span')
            yield f'DESC346 vertex 0 18 {(remaining+23)//24} 11014fac'
            yield f'DESC346 draw 0 {count} 1 1 1'
            yield f'DESC346 binding 0 0 24 {remaining} 0 0 1'
            remaining -= 24 * count
        else:
            yield 'DESC346 draw 0 3 1 1 0'
        yield 'BACK347'
        w,h,p = {1:(640,512,640),6:(8,8,64),8:(320,240,320)}.get(i,(128,128,128))
        yield f'DESC347 image {10 if i==8 else 1} {w} {h} {p} {4*((h-1)*p+w)} 31016fac 1 1 1'
        if i < 8:
            yield 'DESC346 sampler ' + ('0 f00000 8500000' if i==1 else '8000000 f00000 8000000')

def check(text):
    rows = [r for r in text.splitlines() if r.startswith(('DESC346','DESC347','BACK347'))]
    for i,(r,want) in enumerate(zip(rows,expected(),strict=True)):
        if want == 'BACK347':
            if r in ('BACK347 1 1 1 1 0 1 1 0','BACK347 1 1 1 0 1 1 1 0'):
                continue
        elif r == want:
            continue
        raise ValueError(f'unexpected descriptor record {i}')
    return rows

if __name__ == '__main__':
    a,b = [Path(p).read_text() for p in sys.argv[1:]]
    if any(x not in a for x in ('RECORD342 device=1002:13fd','RECORD342 submission filter active',
                                  'RECORD342 stopped before first graphics submit')) or 'CYAN244' in a:
        raise ValueError('recording guard')
    if [r for r in b.splitlines() if r.startswith(('FENCE ','CAPTURE '))] != [
        'FENCE 1 0','FENCE 2 0','FENCE 3 0',
        'CAPTURE f863d91f4006d8d128afd48982936ead8c06e3aaa8cbdb993044d62723f24d9b']:
        raise ValueError('reference frame')
    if check(a) != check(b.split('FENCE 3 0')[0]):
        raise ValueError('tracking flags differ')
    print('Matched 10 draws, 9 image bindings and 8 vertex ranges')
