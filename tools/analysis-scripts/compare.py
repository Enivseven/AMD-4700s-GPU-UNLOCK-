#!/usr/bin/env python3
"""Compare UEFI payload multisets across ROMs and hash PSPTool extractions."""
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
from pathlib import Path

root = Path(__file__).resolve().parents[1]
logs = root / 'logs'
images = defaultdict(lambda: defaultdict(list))
with (logs / 'uefi-inventory.tsv').open() as file:
    for row in csv.DictReader(file, delimiter='\t'):
        key = row['guid'], row['section'].partition(' ')[2]
        images[row['image']][key].append(row)

with (logs / 'uefi-comparisons.tsv').open('w', newline='') as file:
    output = csv.writer(file, delimiter='\t')
    output.writerow(['left', 'right', 'guid', 'section', 'left_names', 'right_names', 'status'])
    for left, right in combinations(sorted(images), 2):
        a, b = images[left], images[right]
        for guid, section in sorted(a.keys() | b.keys()):
            x, y = a.get((guid, section), []), b.get((guid, section), [])
            status = 'left-only' if not y else 'right-only' if not x else (
                'identical' if Counter(r['sha256'] for r in x) == Counter(r['sha256'] for r in y)
                else 'modified')
            output.writerow([left, right, guid, section,
                             ','.join(sorted({r['name'] for r in x})),
                             ','.join(sorted({r['name'] for r in y})), status])

with (logs / 'psp-inventory.tsv').open('w', newline='') as file:
    output = csv.writer(file, delimiter='\t')
    output.writerow(['image', 'entry', 'bytes', 'sha256'])
    for blob in sorted((root / 'extracted/psp').glob('*/*')):
        if blob.is_file():
            data = blob.read_bytes()
            output.writerow([blob.parent.name, blob.name, len(data), hashlib.sha256(data).hexdigest()])
