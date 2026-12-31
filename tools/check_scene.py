"""Round 156 checks against previously verified offscreen captures."""
from solid import Device, Image, edge, faces, poses, znum
from check_triangle import reference
import sys
import time

CROSS=(((32,34,-3000),(226,34,3000),(129,176,0)),
       ((128,12,0),(228,158,-3000),(28,158,3000)))

def check(gpu,solid_path,cross_path,done):
    with Image.open(cross_path) as saved:
        crossing=saved.convert('RGBA').tobytes()
    for pair in (CROSS,CROSS[::-1]):
        if gpu.scene(pair)!=crossing:
            raise ArithmeticError('Intersecting faces')
        done()
    for z in (-8192,8191):
        layer=[[(x,y,z) for x,y,_ in face] for face in CROSS]
        a,b=(reference(f) for f in layer)
        bg=bytes([10,15,30,255])
        expected=b''.join(a[j:j+4] if a[j:j+4]!=bg else b[j:j+4] for j in range(0,len(a),4))
        if gpu.scene(layer)!=expected:
            raise ArithmeticError('Equal-depth or endpoint mismatch')
        done()
    for op,want in [('and',8),('or',43),('min',9),('max',42)]:
        if gpu.apply(op,[9]*512,[42]*512)!=[want]*512:
            raise ArithmeticError('Shader transition')
        done()
    with Image.open(solid_path) as saved:
        for i,points in enumerate(poses(gpu,done)):
            # Use front faces first to reproduce the earlier shared-edge tie rule.
            ordered=sorted(faces(points),key=lambda t:znum(t[0],t[1])<=t[1][2]*edge(*t[0]))
            frame=gpu.scene([face for face,_ in ordered])
            saved.seek(i)
            if frame!=saved.convert('RGBA').tobytes():
                raise ArithmeticError(f'Pose {i} mismatch')
            done()
            print('pose',i,flush=True)

if __name__=='__main__':
    with Device(sys.argv[1]) as gpu:
        check(gpu,*sys.argv[2:],lambda:time.sleep(.38))
