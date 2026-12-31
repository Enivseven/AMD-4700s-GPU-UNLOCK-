"""Three normal-paced replays on an exclusive Round 172 diagnostic node."""
import os
from pathlib import Path
import subprocess
import time

from check_lane_texture import replay
from frame_checkpoint import Checkpoints, FAIL


def run(node, capture, cursor, initial_seq, directory, cooling):
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    checkpoint = Checkpoints(cursor, initial_seq, directory / 'frames.log')
    clean = 'close172 dpm=0 profile=0 pending=0 submissions=0 fences=0 failed=0'

    def review(n):
        cooling()
        checkpoint.review(offset + n)

    for index in range(3):
        offset = 36 * index
        cooling()
        fps = replay(node, capture, review)
        if checkpoint.seq != initial_seq + 2 * (offset + 36):
            raise RuntimeError('Unexpected final fence')
        for _ in range(40):
            time.sleep(.25)
            cooling()
        # The last frame checkpoint may already include postclose.
        log = subprocess.check_output(
            ['journalctl', '-k', '-b', '--no-pager', '-o', 'short-monotonic',
             '--after-cursor=' + cursor], text=True, timeout=4)
        parts = log.split('close172 ')
        if (len(parts) != index + 2 or log.count(clean) != index + 1
                or FAIL.search(log) or 'power profile mode' in log
                or any(part.count('render136 seq=') != 36 for part in parts[:-1])
                or 'render136 seq=' in parts[-1]):
            raise RuntimeError('Unexpected client close or kernel status')
        with (directory / 'complete.tmp').open('w') as f:
            f.write(log)
            f.flush()
            os.fsync(f.fileno())
        os.replace(directory / 'complete.tmp', directory / 'complete.log')
        print('verified', index + 1, checkpoint.seq, round(fps, 3), flush=True)
