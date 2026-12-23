"""Look for three independent ATOM framebuffer instruction sequences."""
from pathlib import Path
from collections import Counter

root = Path(__file__).resolve().parents[1]
signatures = {
    "base": "0105802900f40000",
    "top": "1a0500042c0500fff300000101812900",
    "offset": "0105000057a8010001006b290100",
}
patterns = {name: bytes.fromhex(value) for name, value in signatures.items()}

def scan(label, paths):
    counts = Counter()
    total = 0
    for path in paths:
        if not path.is_file():
            continue
        data = path.read_bytes()
        total += 1
        for name, pattern in patterns.items():
            if pattern in data:
                counts[name] += 1
    print(label, total, *(counts[name] for name in patterns), sep="\t")

print("scope\tfiles\tbase\ttop\toffset")
scan("BC option ROM controls", (root / "extracted/atom-embedded").glob("*.rom"))
scan("BC physical VFCT", [root / "logs/physical-comparison-dec08/bc250-live-vfct.bin"])
for path in sorted((root / "extracted/images").glob("4700s*.fd")):
    scan(path.stem, [path])
    scan(path.stem + " UEFI bodies", (root / "extracted/uefi" / (path.name + ".dump")).rglob("body.bin"))
scan("4700S archived board stock", [root / "recovery-dec06/board-stock.bin"])
