"""One paced rotation and two reverse-order depth checks."""
import argparse
import ctypes as c
import os
from pathlib import Path
import subprocess
import time
import viewer as s

SIZE = 128 * 96 * 4

def show(args):
    if os.geteuid() == 0:
        raise RuntimeError("Run as a regular user")
    ref = Path(args.compare).read_bytes() if args.compare else None
    if ref is not None and len(ref) != 32 * SIZE:
        raise ValueError("Invalid reference length")
    event = (c.c_uint64 * 8)()
    win = ren = tex = None
    s.require(s.init(0x20) == 0)
    try:
        win = s.window(b'4700S | Vulkan depth test | Esc to close',
                       0x2fff0000, 0x2fff0000, 768, 576, 0)
        s.require(win)
        ren = s.renderer(win, -1, 1)
        s.require(ren)
        tex = s.texture(ren, s.RGBA32, 1, 128, 96)
        s.require(tex)
        frames = []
        with subprocess.Popen([str(Path(__file__).with_name('vk-cube-gfx').resolve()), args.device],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as gpu:
            try:
                for n in range(32):
                    gpu.stdin.write(bytes([n]))
                    gpu.stdin.flush()
                    raw = gpu.stdout.read(SIZE)
                    if len(raw) != SIZE or raw.count(bytes([10,15,30,255])) > 11500:
                        raise ValueError(f'Frame {n} short or empty')
                    if ref is not None and raw != ref[n*SIZE:(n+1)*SIZE]:
                        raise ValueError(f'Reference mismatch at frame {n}')
                    if n >= 30 and raw != frames[n-30]:
                        raise ValueError(f'Visibility changed at frame {n}')
                    frames.append(raw)
                    s.require(s.update(tex, None, raw, 512) == 0)
                    s.require(s.copy(ren, tex, None, None) == 0)
                    s.present(ren)
                    end = time.monotonic() + (0.10 if args.quick else 0.45)
                    while time.monotonic() < end:
                        while s.poll(event):
                            kind = c.c_uint32.from_buffer(event).value
                            if kind == 0x100 or (kind == 0x300 and c.c_int32.from_buffer(event,20).value == 27):
                                return
                        time.sleep(.005)
            finally:
                gpu.stdin.close()
                if gpu.wait(timeout=5):
                    raise RuntimeError('Vulkan worker failed')
        if len(set(frames)) != 30:
            raise ValueError('Rotation missing poses')
        if args.save:
            with open(args.save, 'xb') as f:
                f.write(b''.join(frames))
        print('PASS 30 distinct poses, two reverse-order depth checks')
    finally:
        if tex: s.close_texture(tex)
        if ren: s.close_renderer(ren)
        if win: s.close_window(win)
        s.quit_sdl()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('device', choices=['4700s', 'bc250'])
    parser.add_argument('--compare')
    parser.add_argument('--save')
    parser.add_argument("--quick", action="store_true")
    show(parser.parse_args())
