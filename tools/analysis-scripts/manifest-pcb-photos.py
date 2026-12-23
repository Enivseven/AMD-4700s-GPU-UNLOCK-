#!/usr/bin/env python3
"""Create an offline byte/hash/dimension manifest for the preserved PCB photos."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHOTO_DIR = ROOT / "sources/pcb-photos"
ESSAY = "https://techenclave.com/t/discussion-amd-4700s-desktop-kit/251520/253"
URLS = {
    "4700s-rear-test-points.jpg": "https://i.ebayimg.com/images/g/XtwAAeSwCNBoYwii/s-l1600.jpg",
    "4700s-owner-front.jpg": "https://techenclave.com/uploads/default/original/3X/1/d/1dcd10d2e2f01e9a595e6c3861f80d3f6469d489.jpeg",
    "comparators/xbox-series-x-board-front-tweaktown.jpg": "https://static.tweaktown.com/news/7/9/79334_05_amd-4700s-pc-desktop-kit-reveal-partially-disabled-xbox-series-apu_full.jpg",
    "comparators/xbox-series-x-board-rear-tweaktown.jpg": "https://static.tweaktown.com/news/7/9/79334_06_amd-4700s-pc-desktop-kit-reveal-partially-disabled-xbox-series-apu_full.jpg",
}
TOMS_HARDWARE_IMAGES = [
    "7rFd42UBchy4HATDDR7cCm", "6RYNfdFRjfzEYN92Sig8cm", "XrFXEu5yxkzZptExjcnrtm",
    "vF64YgrQQFqPHbkZsXWaBn", "Xomo8ZzwW5SYKWtqhXjnWn", "Bh3jntxHEZoCbRqq6eANrn",
    "SSqJ7apEMNDgfcGkY5Rask", "ExgPtfziz5nYLscXxeDL3k", "kobuWvBqaUoNVUxhGvkPck",
]
ATTACHMENT_IDS = [
    "1a0fabb39f98ea62fa4b09be2a42fcf8b89fba3f", "e7aed8f8bb2a2c7045a30cc543f6ad50be10e3ce",
    "1ee83d901fd18141d328615b95ca116da946f9c5", "c57d856705fc7a9afe85f37e00d6fc69f7e7600f",
    "d0e4e580ca31e89f51d805727dc546f87783855f", "c907cc5eac142755422d99316df15b4e15c7ee58",
    "8dae63a89d356f24e4f59b419baa7cc1a2772ad3", "013f2279223cbd81ada7ec15fb2f21da357376d9",
    "43c19d970c11e446f60bd0aa7df8bfda11d28ea9", "69444e4a3429e7e28814d084a4d358f8c10dcfcb",
    "b5e74b0e3ad8103babc5f6ed05321286465ab62f", "20b98cc4c5adc7d76648d8d858c671166d56aa3c",
    "21b04b5c6c2f05c8a6da61eeb3255d382795ba65", "72763f683333da2c9926a67ac087c7131b07b201",
    "ef26412e12511aa63ecb0b34e11be519d633d60e", "51183edade2b7d95d29d0f14e94c9cb699968760",
    "d6dc8bdcdb2f413740c90b7db2f6093d1cfc8c4f", "9ff21caa40a1cffa28f575a650869afb896ff43b",
    "6994ce58cb0e2ba03febf6a95ba79cb141319168",
]

def jpeg_dimensions(data: bytes) -> str:
    if not data.startswith(b"\xff\xd8"):
        return "not-jpeg"
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        i += 2
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            continue
        if i + 2 > len(data):
            break
        size = int.from_bytes(data[i:i + 2], "big")
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF) and i + 7 <= len(data):
            h = int.from_bytes(data[i + 3:i + 5], "big")
            w = int.from_bytes(data[i + 5:i + 7], "big")
            return f"{w}x{h}"
        if size < 2:
            break
        i += size
    return "unknown"

rows = []
for name, url in URLS.items():
    p = PHOTO_DIR / name
    data = p.read_bytes()
    rows.append((str(p.relative_to(ROOT)), len(data), jpeg_dimensions(data), sha256(data).hexdigest(), url))
for n, image_id in enumerate(TOMS_HARDWARE_IMAGES, 1):
    p = PHOTO_DIR / "toms-hardware-2021" / f"4700s-board-{n:02}.jpg"
    data = p.read_bytes()
    url = f"https://cdn.mos.cms.futurecdn.net/{image_id}.jpg"
    rows.append((str(p.relative_to(ROOT)), len(data), jpeg_dimensions(data), sha256(data).hexdigest(), url))
for n, attachment_id in enumerate(ATTACHMENT_IDS, 1):
    p = PHOTO_DIR / "techenclave-essay" / f"amd_4700s-{n:02}.jpeg"
    data = p.read_bytes()
    url = f"https://techenclave.com/uploads/default/original/3X/{attachment_id[0]}/{attachment_id[1]}/{attachment_id}.jpeg"
    rows.append((str(p.relative_to(ROOT)), len(data), jpeg_dimensions(data), sha256(data).hexdigest(), url))
pdf = ROOT / "sources/datasheets/NCP81022.pdf"
rows.append((str(pdf.relative_to(ROOT)), pdf.stat().st_size, "PDF", sha256(pdf.read_bytes()).hexdigest(),
             "https://media.digikey.com/pdf/Data%20Sheets/ON%20Semiconductor%20PDFs/NCP81022.pdf"))
out = ROOT / "logs/pcb-photo-manifest.tsv"
with out.open("w") as f:
    f.write("path\tbytes\tdimensions\tsha256\tsource_url\n")
    for row in rows:
        f.write("\t".join(map(str, row)) + "\n")
print(f"wrote {len(rows)} records to {out.relative_to(ROOT)}")
