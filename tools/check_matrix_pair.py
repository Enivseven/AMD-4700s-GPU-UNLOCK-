"""One dispatch per pair. Compare FP32 results with a scalar reference."""
import sys,struct,time
from cyan_compute import Device
from check_matrix import inputs,reference

def check(node,after_job=None):
    with Device(node) as gpu:
        ident=[float(i%16==(i//16)%16) for i in range(512)]
        a,b=inputs(148)
        for j,(left,right) in enumerate([(a,ident),(ident,b),(a,b),(b,a),inputs(149),inputs(150)]):
            actual=gpu.matrix_pair(left,right)
            expected=reference(left,right)
            if struct.pack('<512f',*actual)!=struct.pack('<512f',*expected):
                raise ArithmeticError(f'matrix mismatch at pair {j}')
            print('pair',j,512,flush=True)
            time.sleep(.4)
            if after_job:after_job(j+1)
if __name__=='__main__':
    check(sys.argv[1])
