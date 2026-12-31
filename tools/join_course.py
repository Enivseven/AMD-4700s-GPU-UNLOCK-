"""Combine four consecutive Lane Shift sections for playback."""
import argparse
from PIL import Image

def join(inputs,output):
    frames=[]
    for path in inputs:
        with Image.open(path) as src:
            if src.n_frames!=24 or src.size!=(128,96):
                raise ValueError(f'Unexpected recording format in {path}')
            for i in range(24):
                src.seek(i)
                frames.append(src.convert('RGBA'))
    if len(frames)!=96:
        raise ValueError('Expected four recordings')
    frames[0].save(output,format='PNG',save_all=True,append_images=frames[1:],
                   duration=[92]*95+[1100],loop=0)
    with Image.open(output) as saved:
        if saved.n_frames!=96:
            raise ArithmeticError('Unexpected length')
        for i,frame in enumerate(frames):
            saved.seek(i)
            if frame.tobytes()!=saved.convert('RGBA').tobytes():
                raise ArithmeticError('Recording mismatch')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs',nargs=4)
    parser.add_argument('output')
    args=parser.parse_args()
    join(args.inputs,args.output)
