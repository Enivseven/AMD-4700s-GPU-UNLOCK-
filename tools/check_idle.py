"""Check six texture jobs, three client closes and the intervening idle periods."""
import os
import subprocess
import time
from pathlib import Path

from check_texture import Device, cases, reference
from frame_checkpoint import Checkpoints, FAIL


def check_idle(node, cursor, initial_seq, directory, check_cooling):
    """Run on an exclusive, already initialized diagnostic node."""
    def verify_close(expected):
        text = subprocess.check_output(
            ["journalctl", "-k", "-b", "--no-pager", "-o", "short-monotonic",
             "--after-cursor=" + cursor], text=True, timeout=3)
        if FAIL.search(text) or "power profile mode" in text:
            raise RuntimeError("Check kernel messages")
        closes = [row for row in text.splitlines() if "close172 " in row]
        clear = "profile=0 pending=0 submissions=0 fences=0 failed=0"
        if len(closes) != expected or any(clear not in row for row in closes):
            raise RuntimeError(closes)
        print(closes[-1].split("prime: ")[-1], flush=True)
        with open(directory / "idle.tmp", "w") as log:
            log.write(text)
            log.flush()
            os.fsync(log.fileno())
        os.replace(directory / "idle.tmp", directory / "idle.log")

    directory = Path(directory)
    directory.mkdir(mode=0o700)
    ck = Checkpoints(cursor, initial_seq, directory / "checkpoints.log")
    frames = list(cases())
    for i in range(3):
        check_cooling()
        with Device(node) as gpu:
            if gpu.minor != 8:
                raise RuntimeError("Unexpected driver ABI")
            for j in range(2):
                check_cooling()
                faces, tex = frames[2*i+j]
                ref, _ = reference(faces, tex)
                if gpu.texture(faces, tex) != ref or gpu.retries:
                    raise RuntimeError("Pixel or pacing failure")
                ck.review(2*i+j+1)
                print("match", ck.count, ck.seq, flush=True)
                if not j:
                    time.sleep(.4)
        for _ in range(12):
            time.sleep(.25)
            check_cooling()
        verify_close(i+1)
    for _ in range(20):
        time.sleep(.25)
        check_cooling()
    verify_close(3)
    return ck
