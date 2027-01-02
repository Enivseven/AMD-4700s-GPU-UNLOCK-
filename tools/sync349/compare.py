"""Offline R349 comparison. Takes two recordings and the paired BC reference log."""
from pathlib import Path
import sys

def need(ok):
    if not ok:
        raise ValueError('incomplete or inconsistent startup stream')

def stream(s, strong):
    lines=[x for x in s.splitlines() if x.startswith(('SYNC349 ', 'LAB344 '))]
    flags='1 0 1 0 1 1 1' if strong else '0 0 1 0 0 1 0'
    need(lines[:3]==['SYNC349 input '+flags]*3)
    need(lines[3]==f'LAB344 begin {1169 if strong else 1163}' and lines[-1]=='LAB344 end')
    body=lines[4:-1]
    need([x for x in body if x.startswith('LAB344 draw ')]==
         ['LAB344 draw '+str(n) for n in (3,6,6,1536,1536,120,6,6,78,3)])
    need(sum(int(x.split()[3]) for x in body if x.startswith('LAB344 pkt '))==(1169 if strong else 1163))
    releases=['SYNC349 release '+x+' 23000000' for x in
              ('40052b','40c52b','40f52b','70f514','70f514','703514')]
    acquire='SYNC349 acquire 0 10080'
    need([x for x in body if x.startswith('SYNC349 ')] ==
         releases[:5]+([acquire] if strong else [])+releases[5:])
    pos=body.index('LAB344 draw 78')
    k=body.index(releases[4],pos)
    need(body[k-1]=='LAB344 pkt c0064900 8')
    need(body[k+1]=='LAB344 pkt c0053c00 7')
    need(body.index('LAB344 draw 3',pos)>k+2)
    if strong:
        need(body[k+2:k+4]==['LAB344 pkt c0065800 8',acquire])
        body[k+2:k+4]=['LAB344 pkt c0004200 2']
    else:
        need(body[k+2]=='LAB344 pkt c0004200 2')
    return body

def compare(a,b,ref):
    need(ref.count('POLICY false\n')==ref.count('POLICY true\n')==1)
    first,second=ref.split('POLICY false\n')[1].split('POLICY true\n')
    results=[]
    for i,(target,bc) in enumerate(((a,first),(b,second))):
        need('RECORD342 submission filter active' in target and 'RECORD342 device=1002:13fd' in target)
        need('RECORD342 stopped before first graphics submit' in target and 'CYAN244' not in target)
        need([x for x in bc.splitlines() if x.startswith(('FENCE ','CAPTURE '))]==[
            'FENCE 1 0','FENCE 2 0','FENCE 3 0',
            'CAPTURE f863d91f4006d8d128afd48982936ead8c06e3aaa8cbdb993044d62723f24d9b'])
        frame=bc.split('FENCE 2 0\n')[1].split('FENCE 3 0\n')[0]
        results.extend([stream(target,i),stream(frame,i)])
    need(all(r==results[0] for r in results))

if __name__=='__main__':
    args=[Path(x).read_text() for x in sys.argv[1:]]
    compare(*args)
    print('Matched both devices and isolated one graphics packet substitution')
    a,b,c=args
    for s,t in [('release 70f514','release 40f514'),('acquire 0 10080','acquire 0 10000'),
                ('draw 78','draw 77'),('begin 1169','begin 1163'),('c0053c00','c0053c01'),
                ('SYNC349 input','MISSING'),('submission filter active','unknown')]:
        need(s in b)
        try: compare(a,b.replace(s,t),c)
        except ValueError: continue
        raise AssertionError(s)
    print('Rejected seven modified traces')
