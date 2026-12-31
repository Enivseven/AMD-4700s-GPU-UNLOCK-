"""Measure 24 verified synchronous scene calls. Driver trial settings are external."""
import sys
import time
from weave import Device, Image, panels

def measure(node,baseline,ms,review=None):
    if ms not in (250,125,83):
        raise ValueError('Unexpected trial interval')
    with Image.open(baseline) as im:
        if im.n_frames!=24 or im.size!=(128,96):
            raise ValueError('Expected Round 157 recording')
        images=[]
        for i in range(24):
            im.seek(i)
            images.append(im.convert('RGBA').tobytes())
    with Device(node) as gpu:
        ready=0
        for i,expected in enumerate(images):
            faces=panels(i)
            time.sleep(max(0,ready-time.monotonic()))
            t=time.monotonic()
            frame=gpu.scene(faces)
            end=time.monotonic()
            ready=end+(ms+6)/1000
            if frame!=expected:
                raise ArithmeticError(f'Pixel mismatch at frame {i}')
            print(i,round(t*1000,3),round((end-t)*1000,3),gpu.retries,flush=True)
            if review:
                review(i+1)

if __name__=='__main__':
    measure(sys.argv[1],sys.argv[2],int(sys.argv[3]))
