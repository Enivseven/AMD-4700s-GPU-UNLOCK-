#!/usr/bin/env python3
"""Report static presence of BC-style SMN/unlock queue handlers in saved SMUs."""

from __future__ import annotations

import json
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
QUEUE_DIR = ROOT / "logs/xtensa"
BODY_DIR = ROOT / "extracted/smu/body"
IMAGES = [
    # Keep the actual source revision for the public BIOS3 exploit separate
    # from BC P5, whose ring base differs by 0x50.
    ("BC BIOS3 0.58.6.0 (exploit source)", "bc250-bios3-0586-queues.json",
     "extracted/smu/body-bc3/SMU_OFFCHIP_FW~0x8_0.58.6.0.body.bin",
     "bc250-bios3-0586-listing", "source"),
    ("BC P5 0.58.7.1 (comparison only)", "bc250-smu0587-queues.json",
     "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin",
     "bc250-smu0587-body", "comparison"),
    ("4700S board 0.46.E.0", "board-smu046e-queues.json",
     "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin",
     "board-smu046e-body", "inferred"),
    ("4700S C03 0.46.D.0", "c03-smu046d-queues.json",
     "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin",
     "c03-smu046d-body", "crosschecked"),
    ("4700S C06 0.46.10.0", "c06-smu04610-queues.json",
     "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin",
     "c06-smu04610-body", "inferred"),
    ("4700S C07 0.46.11.0", "c07-smu04611-queues.json",
     "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin",
     "c07-smu04611-body", "inferred"),
    ("4700S C0A 0.46.12.0", "c0a-smu04612-queues.json",
     "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin",
     "c0a-smu04612-body", "inferred"),
]
TARGETS = {2: (0x0A, 0x23), 3: (0x28, 0x29, 0x2A, 0x2B, 0x2C)}


def get_entries(queue_doc: dict) -> dict[tuple[int, int], dict]:
    found = {}
    for queue in queue_doc["queues"]:
        qid = queue["queue_id"]
        for entry in queue["entries"]:
            mid = entry["message_id"]
            if qid in TARGETS and mid in TARGETS[qid]:
                found[qid, mid] = entry
    return found


def q2_23_ring_base(listing_base: str, body_path: Path, queue_doc: dict) -> int | None:
    """Resolve the final L32R a14 ring base used by Q2:0x23."""
    entry = get_entries(queue_doc).get((2, 0x23))
    if not entry or entry.get("handler") is None:
        return None
    function_file = QUEUE_DIR / f"{listing_base}.functions.tsv"
    instruction_file = QUEUE_DIR / f"{listing_base}.instructions.tsv"
    functions = function_file.read_text().splitlines()
    start = entry["handler"]
    pos = next(i for i, line in enumerate(functions) if line.startswith(f"{start:08x}\t"))
    end = int(functions[pos + 1].split("\t", 1)[0], 16)
    body = body_path.read_bytes()
    refs = []
    for line in instruction_file.read_text().splitlines():
        fields = line.split("\t")
        try:
            address = int(fields[0], 16)
        except (ValueError, IndexError):
            continue
        if start <= address < end and "l32r a14," in fields[2]:
            literal = int(fields[2].rsplit("0x", 1)[1], 16)
            refs.append(struct.unpack_from("<I", body, literal)[0])
    return refs[-1] if refs else None


def main() -> None:
    print("# Offline Q3 SMN command and BC unlock-prerequisite audit")
    print("\nQueue-map evidence only; this does not execute mailbox commands.\n")
    print("| Firmware | Q2:0A | Q2:23 | Q3:28 | Q3:29 | Q3:2A | Q3:2B | Q3:2C | Q2:23 ring base (L32R a14) | ring + 243×16 (evidence status) | 0x7b3c dword in SMU |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for label, json_name, body_name, listing_base, evidence in IMAGES:
        qdoc = json.loads((QUEUE_DIR / json_name).read_text())
        entries = get_entries(qdoc)
        cells = []
        for qid, mids in TARGETS.items():
            for mid in mids:
                e = entries.get((qid, mid))
                if e is None or not e.get("handler_entry_valid") or e.get("handler") is None:
                    cells.append("missing")
                else:
                    cells.append(f"`{e['handler']:#x}` / gate `{e['gate']:#x}`")
        body = (ROOT / body_name).read_bytes()
        ring_base = q2_23_ring_base(listing_base, ROOT / body_name, qdoc)
        cells.append(f"`{ring_base:#x}`" if ring_base is not None else "unresolved")
        # The exploit's 0x19780 target is specific to its BIOS3 source image.
        # Show the arithmetic for comparisons, but state evidence separately.
        candidate = ring_base + 243 * 16 if ring_base is not None else None
        cells.append(f"`{candidate:#x}` ({evidence})" if candidate is not None else "unresolved")
        hits = [i for i in range(len(body)) if body.startswith(struct.pack("<I", 0x7B3C), i)]
        cells.append(", ".join(f"`{o:#x}`" for o in hits) if hits else "none")
        print(f"| {label} | " + " | ".join(cells) + " |")
    print("\nInterpretation: Q2:0A and Q2:23 are the BC unlock routine's transfer-engine and transfer-table-pointer commands; both are present with gate `0x6` in every saved 4700S image. Q3:28/29/2A/2B/2C are tagged `0x201`; BC source calls 2A/2B/2C secure SMN operations. The public exploit is for BIOS3 0.58.6.0: its exact source-image target is 0x19780, which equals that image's ring base 0x18850 + 243*16. BC P5 is a different image: its arithmetic result 0x197d0 is not the public exploit target and must not be presented as one. C03's 0x193f0 is cross-checked against its independently resolved table-pointer slot 0x193f4 minus four. Other 4700S arithmetic results remain unverified candidates. The `0x7b3c` dword column is only a literal scan; the EFI supplies target/key at runtime. Handler presence does not establish BC unlock compatibility or GPU wake.")


if __name__ == "__main__":
    main()
