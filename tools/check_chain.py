from cyan_compute import Device
import random,sys
rng=random.Random(1401)
x,y,z=([rng.getrandbits(32) for i in range(777)] for _ in range(3))
with Device(sys.argv[1]) as d:
    p=d.apply('mul',x,y)
    q=d.add(p,z)
    a=d.apply('xor',q,x)
    b=d.apply('max',a,y)
    expected=[max((((u*v+w)&0xffffffff)^u),v) for u,v,w in zip(x,y,z)]
    if b!=expected:raise ArithmeticError('mismatch')
    print('Verified 777 chained results')
