#!/usr/bin/env python3
"""Map indirect Xtensa call sites reachable from C03 feature callbacks.

This is a bounded static audit: it follows direct CALL8 edges only, to depth
four, then reports CALLX8 sites in that closure. It does not infer a runtime
target for arbitrary function pointers.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import re
import struct
from collections import defaultdict, deque
from pathlib import Path


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", type=Path, default=Path("."))
    ap.add_argument("--output", type=Path, default=Path("logs/xtensa/c03-indirect-feature-dispatch.tsv"))
    args = ap.parse_args()
    root = args.project
    body = (root / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin").read_bytes()
    fn_entries = sorted(int(r["entry"], 16) for r in rows(root / "logs/xtensa/c03-smu046d-body.functions.tsv"))

    def owner(addr: int) -> int | None:
        i = bisect.bisect_right(fn_entries, addr) - 1
        return fn_entries[i] if i >= 0 else None

    ins = rows(root / "logs/xtensa/c03-smu046d-body.instructions.tsv")
    calls: dict[int, set[int]] = defaultdict(set)
    by_fn: dict[int, list[tuple[int, str]]] = defaultdict(list)
    xrefs: list[tuple[int, int, str, str]] = []
    for r in ins:
        addr = int(r["address"], 16)
        fn = owner(addr)
        if fn is None:
            continue
        op = r["mnemonic_and_operands"].strip()
        by_fn[fn].append((addr, op))
        if op.startswith("call8 "):
            m = re.search(r"0x([0-9a-fA-F]+)", op)
            target = owner(int(m.group(1), 16)) if m else None
            if target is not None:
                calls[fn].add(target)
        m = re.fullmatch(r"l32r\s+(\w+),\s*0x([0-9a-fA-F]+)", op)
        if m:
            lit = int(m.group(2), 16)
            if lit + 4 <= len(body):
                value = struct.unpack_from("<I", body, lit)[0]
                xrefs.append((addr, value, m.group(1), op))

    # The C03 feature callback pair table was independently extracted from
    # the body; preserve both transition directions.
    callbacks = rows(root / "logs/xtensa/c03-smu046d-feature-callback-pointer-pair.tsv")
    out: list[dict[str, str]] = []
    for cb in callbacks:
        for direction, key in (("disable", "c03-smu046d-disable"), ("enable", "c03-smu046d-enable")):
            start = int(cb[key], 16)
            first = owner(start) if start else None
            if first is None:
                continue
            dist = {first: 0}
            q = deque([first])
            while q:
                fn = q.popleft()
                if dist[fn] >= 4:
                    continue
                for callee in calls[fn]:
                    if callee not in dist:
                        dist[callee] = dist[fn] + 1
                        q.append(callee)
            for fn in sorted(dist):
                for addr, op in by_fn[fn]:
                    m = re.fullmatch(r"callx8\s+(\w+)", op)
                    if not m:
                        continue
                    out.append({
                        "index": cb["index"], "direction": direction,
                        "callback": f"{start:#x}", "caller_function": f"{fn:#x}",
                        "call_site": f"{addr:#x}", "indirect_register": m.group(1),
                        "direct_call8_depth": str(dist[fn]),
                    })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fields = ("index", "direction", "callback", "caller_function", "call_site", "indirect_register", "direct_call8_depth")
    with args.output.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(out)

    base_refs = [(a, v, reg, op) for a, v, reg, op in xrefs if v == 0xAA90]
    print(f"Feature callback table: {len(callbacks)} indices; indirect closure sites: {len(out)} rows")
    print("Unique indirect sites:", ", ".join(sorted({r["call_site"] for r in out})) or "none")
    print("Literal xrefs to global context 0xAA90:", "; ".join(f"{a:#x} {op}" for a, _, _, op in base_refs) or "none")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
