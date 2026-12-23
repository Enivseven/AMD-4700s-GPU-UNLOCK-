#!/usr/bin/env python3
"""Compare current files to an independently preserved historical SHA256SUMS."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


def load_manifest(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line_no, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            digest, name = line.split("  ", 1)
        except ValueError as exc:
            raise SystemExit(f"{path}:{line_no}: malformed checksum row") from exc
        result[name.removeprefix("./")] = digest.lower()
    return result


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="project root")
    parser.add_argument("--baseline", type=Path, default=Path("logs/remote-baselines/main-SHA256SUMS-2026-12-06"))
    parser.add_argument("--current", type=Path, default=Path("logs/SHA256SUMS"))
    args = parser.parse_args()

    old = load_manifest(args.baseline)
    current = load_manifest(args.current)
    common = sorted(old.keys() & current.keys())
    missing: list[str] = []
    changed: list[str] = []
    unchanged: list[str] = []
    for name in common:
        path = args.root / name
        if not path.is_file():
            missing.append(name)
            continue
        actual = sha256(path)
        if actual == old[name]:
            unchanged.append(name)
        else:
            changed.append(name)

    original_common = [n for n in common if n.startswith("originals/")]
    original_unchanged = [n for n in unchanged if n.startswith("originals/")]
    print(f"historical entries: {len(old)}")
    print(f"current entries: {len(current)}")
    print(f"common paths: {len(common)}")
    print(f"common paths matching historical file hashes: {len(unchanged)}")
    print(f"common paths with different current file hashes: {len(changed)}")
    print(f"common paths missing on disk: {len(missing)}")
    print(f"original firmware/download paths common: {len(original_common)}")
    print(f"original firmware/download paths matching: {len(original_unchanged)}")
    if changed:
        print("different paths:")
        print("\n".join(changed))
    if missing:
        print("missing paths:")
        print("\n".join(missing))


if __name__ == "__main__":
    main()
