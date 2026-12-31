"""Small supervised controller for the five-lane game, with FP32 GPU inference."""
import itertools
import json
import random
from pathlib import Path
from check_matrix import reference

MODEL = Path(__file__).with_name('steering.json')

def goal(lane, blocks):
    target = min((i for i in range(5) if i not in blocks), key=lambda i: abs(lane-i))
    return (target > lane) - (target < lane)

def inputs(lane, blocks):
    return [int(i==lane) for i in range(5)] + [int(i in blocks) for i in range(5)] + [1]

def train():
    rng = random.Random(4700)
    samples = [(inputs(l,b),goal(l,b)+1) for b in itertools.combinations(range(5),3) for l in range(5)]
    w = [[rng.uniform(-.45,.45) for _ in range(15)] for _ in range(11)]
    v = [[rng.uniform(-.45,.45) for _ in range(3)] for _ in range(16)]
    for epoch in range(800):
        rng.shuffle(samples)
        errors = 0
        for x,label in samples:
            active = [i for i,a in enumerate(x) if a]
            h = [max(0,sum(w[i][j] for i in active)) for j in range(15)]+[1]
            out = [sum(a*b[k] for a,b in zip(h,v)) for k in range(3)]
            other = max((k for k in range(3) if k!=label),key=out.__getitem__)
            if out[label]-out[other]>=1:
                continue
            errors += 1
            for j,a in enumerate(h):
                if a>0:
                    if j<15:
                        d = .04*(v[j][label]-v[j][other])
                        for i in active:
                            w[i][j] += d
                    v[j][label] += .04*a
                    v[j][other] -= .04*a
        if not errors:
            break
    if errors:
        raise ArithmeticError('Training did not converge')
    w = [row+[int(i==10)] for i,row in enumerate(w)] + [[0]*16 for _ in range(5)]
    v = [row+[0]*13 for row in v]
    return [[round(a*256)/256 for row in matrix for a in row] for matrix in (w,v)]

def predict(gpu, states, model, done):
    if not 1<=len(states)<=32:
        raise ValueError('One batch holds up to 32 lane states')
    w,v = model
    x = [a for lane,blocks in states for a in inputs(lane,blocks)+[0]*5]
    x += [0]*(512-len(x))
    def verify(actual,expected):
        if actual!=expected:
            raise ArithmeticError('GPU output differs from FP32 reference')
        done()
        return actual
    h = verify(gpu.matrix_pair(x,w*2),reference(x,w*2))
    h = verify(gpu.fp32([('max','y')],h,[0]*512),[max(a,0) for a in h])
    y = verify(gpu.matrix_pair(h,v*2),reference(h,v*2))
    return [max(range(3),key=y[i:i+3].__getitem__)-1 for i in range(0,len(states)*16,16)]

if __name__=='__main__':
    MODEL.write_text(json.dumps(train(),separators=(',',':'))+'\n')
