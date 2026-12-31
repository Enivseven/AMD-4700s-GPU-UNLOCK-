"""Use unsigned GPU max for per-pixel visibility, including intersecting faces."""
import sys
import time
from fractions import Fraction
from solid import BG, N, Device, Image, edge, faces, poses, reference, znum

def resolve(gpu,layers,done,reverse):
    # The low bits choose the front face on equal depth, then the lower index.
    buckets={}
    oracle={}
    colors=[]
    for index,(face,front) in enumerate(layers):
        area=edge(*face)
        xy=[v[:2] for v in face]
        buf=gpu.triangle(xy)
        done()
        if buf!=reference(xy):
            raise ArithmeticError('Triangle mismatch')
        colors.append(buf)
        priority=4*int(front)+3-index
        for i in range(N):
            j=4*i
            if buf[j:j+4]==BG:
                continue
            num=znum(face,(2*(i%128)+1,2*(i//128)+1))
            depth=8192*32768+(num*32768)//area
            if not 0<=depth<2**29:
                raise ValueError('Depth range')
            buckets.setdefault(i,[]).append((depth<<3)|priority)
            candidate=(Fraction(num,area),priority)
            if i not in oracle or candidate>oracle[i]:
                oracle[i]=candidate
    if reverse:
        for items in buckets.values():
            items.reverse()
    keys={i:items[0] for i,items in buckets.items()}
    comparisons=0
    for level in range(1,len(layers)):
        pixels=[i for i,items in buckets.items() if len(items)>level]
        for offset in range(0,len(pixels),512):
            batch=pixels[offset:offset+512]
            x=[keys[i] for i in batch]
            y=[buckets[i][level] for i in batch]
            result=gpu.apply('max',x,y)
            done()
            if result!=list(map(max,x,y)):
                raise ArithmeticError('Unsigned comparison mismatch')
            keys.update(zip(batch,result))
            comparisons+=len(batch)
    out=bytearray(BG*N)
    wins=[0]*len(layers)
    for i,key in keys.items():
        if key&7!=oracle[i][1]:
            raise ArithmeticError('Inexact visibility')
        winner=3-(key&3)
        if len(buckets[i])>1:
            wins[winner]+=1
        j=4*i
        out[j:j+4]=colors[winner][j:j+4]
    return Image.frombytes('RGBA',(128,96),bytes(out)),comparisons,wins

def run(node,baseline,output,after_job=None):
    count=0
    def done():
        nonlocal count
        count+=1
        time.sleep(.38)
        if after_job:
            after_job(count)
    crossing=[(((32,34,-3000),(226,34,3000),(129,176,0)),False),
              (((128,12,0),(228,158,-3000),(28,158,3000)),False)]
    with Device(node) as gpu, Image.open(baseline) as saved:
        if saved.n_frames!=24:
            raise ValueError('Expected Round 154 recording')
        first=None
        for rev in (False,True):
            frame,hits,wins=resolve(gpu,crossing,done,rev)
            if not all(wins) or (rev and frame.tobytes()!=first):
                raise ArithmeticError('Crossing order mismatch')
            first=frame.tobytes()
            print('cross',int(rev),count,hits,*wins,flush=True)
        frame.save(output)
        for i,points in enumerate(poses(gpu,done)):
            layers=[(f,znum(f,o)>o[2]*edge(*f)) for f,o in faces(points)]
            frame,hits,wins=resolve(gpu,layers,done,i%2)
            saved.seek(i)
            if frame.tobytes()!=saved.convert('RGBA').tobytes():
                raise ArithmeticError(f'Pose {i} mismatch')
            print('pose',i,count,hits,*wins,flush=True)

if __name__=='__main__':
    run(*sys.argv[1:])
