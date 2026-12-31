"""Compute per-element squared differences on the GPU and reduce on the CPU."""
from cyan_compute import Device
import random,sys

def check(node):
    rng=random.Random(144)
    a=[rng.randrange(256) for _ in range(4001)]
    b=[rng.randrange(256) for _ in range(4001)]
    with Device(node) as gpu:
        squares=gpu.program([('sub','y'),('mul','acc')],a,b)
    if squares!=[(x-y)**2 for x,y in zip(a,b)]:
        raise ArithmeticError('Squared difference mismatch')
    print('Verified',len(squares),'squares, total',sum(squares))

if __name__=='__main__':
    check(sys.argv[1])
