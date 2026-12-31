"""Save and validate one Cyan compute completion at a time."""
import json
import os
import re
import subprocess
import time

FAIL = re.compile(r"partial124|hardware fence pending|page fault|GCVM_L2_PROTECTION_FAULT_STATUS:|WARNING:|kernel BUG|Oops:|MODE1 reset|stop unconfirmed|rc=-")

def validate(text, previous, kind="frame"):
    if FAIL.search(text):
        raise RuntimeError("Kernel fault during replay")
    def fields(tag):
        lines = [line for line in text.splitlines() if tag in line]
        if len(lines) != 1:
            raise RuntimeError(f"Expected one {tag} record")
        return dict(re.findall(r"(\w+)=(\S+)", lines[0]))
    sched = fields("sched119 trial=")
    shader = fields("shader119 trial=")
    result = fields("render136 seq=")
    if kind not in ("frame", "matrix", "relu"):
        raise ValueError("Invalid job type")
    end = previous + 2
    if not (int(sched["start"]) == previous and sched["verified"] == "1"
            and int(sched["mapping"]) == previous + 1 and sched["status"] == "1"
            and 0 < int(sched["vmid"]) < 8
            and sched["trial"] == shader["trial"] == "1"
            and int(sched["emitted"]) == int(sched["completed"]) == end
            and int(shader["seq"]) == int(result["seq"]) == end
            and result["rc"] == "0" and result["frame"] == str(int(kind=="frame"))
            and result["fp32"] == str(int(kind!="frame"))
            and result["matrix"] == str(int(kind=="matrix"))
            and result["steps"] == str(int(kind=="relu"))
            and shader["valid"] == ("12288/12288" if kind=="frame" else "512/512")
            and text.count("credits=0 rc=0") == 1
            and all(int(shader[key], 0) == 0 for key in
                    ("wrong","missing","outside","inconsistent","check","guard_changes","first","last"))):
        raise RuntimeError(f"Invalid frame ending at fence {end}")
    return end

class Checkpoints:
    """Supply a fresh kernel cursor before the first frame and a private output path."""
    def __init__(self, cursor, previous, path):
        if not cursor:
            raise ValueError("Missing starting cursor")
        self.cursor = cursor
        self.seq = previous
        self.count = 0
        self.path = path
        with open(path, "x", opener=lambda p, flags: os.open(p, flags, 0o600)):
            pass

    def review(self, count, kind="frame"):
        if count == self.count:
            return
        if count != self.count + 1:
            raise RuntimeError("Skipped frame")
        for _ in range(25):
            out = subprocess.check_output(
                ["journalctl","-k","-b","--no-pager","-o","json",
                 "--after-cursor="+self.cursor], text=True, timeout=2)
            rows = [json.loads(line) for line in out.splitlines() if line.strip()]
            text = "".join(f"[{int(row['__MONOTONIC_TIMESTAMP']) / 1e6:12.6f}] {row['MESSAGE']}\n"
                           for row in rows)
            cursor = rows[-1]["__CURSOR"] if rows else ""
            if FAIL.search(text):
                raise RuntimeError("Kernel fault during replay")
            if cursor.strip() and "render136 seq=" in text:
                seq = validate(text, self.seq, kind)
                with open(self.path, "a") as log:
                    log.write(text)
                    log.flush()
                    os.fsync(log.fileno())
                self.seq, self.cursor, self.count = seq, cursor.strip(), count
                return
            time.sleep(.08)
        raise TimeoutError("Missing completion")
