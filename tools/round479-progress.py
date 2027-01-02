"""Offline check of the interrupted presentation window. No hardware access."""
from pathlib import Path
import collections
import csv

with Path(__file__).with_name("round478-720p-interrupted.csv").open() as stream:
    rows = [r for r in csv.DictReader(stream)
            if float(r["seconds_since_first_present"]) >= 0]
assert len(rows) == 4061
pairs = list(zip(rows, rows[1:]))
ms = [round(1000 * (float(b["seconds_since_first_present"]) -
                    float(a["seconds_since_first_present"]))) for a,b in pairs]
print("Sample intervals and min/max milliseconds", len(ms), min(ms), max(ms))
for key in ("gfx_commits", "processed", "written", "signals", "fallback", "signal_errors"):
    changes = [int(b[key])-int(a[key]) for a,b in pairs]
    print(key, "min/max delta", min(changes), max(changes))
    assert min(changes) > 0 if key not in ("fallback", "signal_errors") else not any(changes)
print("Target minus processed", collections.Counter(
    int(r["target"])-int(r["processed"]) for r in rows))
assert all(r["written"] == r["processed"] for r in rows)
assert int(rows[0]["processed"]) < 32768 < int(rows[-1]["processed"])
