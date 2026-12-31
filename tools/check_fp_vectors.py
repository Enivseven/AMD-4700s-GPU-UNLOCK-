"""Verify GPU products and squared differences. Python computes the final sums."""
import math
import random
import struct
import sys
from cyan_compute import Device

def f32(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]

def check(node):
    rng=random.Random(147)
    x,y=([f32(rng.uniform(-2,2)) for _ in range(4001)] for _ in range(2))
    with Device(node) as gpu:
        for name,steps,reference in [
            ('products',[('mul','y')],[f32(a*b) for a,b in zip(x,y)]),
            ('squares',[('sub','y'),('mul','acc')],[f32(f32(a-b)**2) for a,b in zip(x,y)])]:
            result=gpu.fp32(steps,x,y)
            if struct.pack('<4001f',*result)!=struct.pack('<4001f',*reference):
                raise ArithmeticError(name)
            print(name,len(result),math.fsum(result),flush=True)

if __name__=='__main__':
    check(sys.argv[1])
