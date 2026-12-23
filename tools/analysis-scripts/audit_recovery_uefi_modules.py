#!/usr/bin/env python3
"""Hash selected PEI TE bodies in saved recovery images using bundled UEFIExtract.

This is offline analysis only. UEFIExtract writes beside its input, so each
image is copied to a temporary directory before the tool is run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

MODULES = ("AmdNbioGfxARIPei", "AmdNbioBaseARIPei")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inspect(tool: Path, label: str, image: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="4700s-uefi-module-audit-") as temp:
        copied = Path(temp) / f"{label}.bin"
        shutil.copyfile(image, copied)
        subprocess.run([str(tool), str(copied), "all"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        dump = Path(str(copied) + ".dump")
        modules = {}
        for module in MODULES:
            hits = [p for p in dump.rglob("body.bin")
                    if module in str(p) and "TE image section" in str(p)]
            if len(hits) != 1:
                raise RuntimeError(f"{label}: expected one {module} TE body, found {len(hits)}")
            modules[module] = {
                "size": hits[0].stat().st_size,
                "sha256": sha256(hits[0]),
            }
        report = Path(str(copied) + ".report.txt")
        file_rows = 0
        if report.exists():
            for line in report.read_text(errors="replace").splitlines():
                cols = [x.strip() for x in line.split("|")]
                if len(cols) >= 6 and cols[0] == "File":
                    try:
                        if int(cols[2], 16) >= 0x20000:
                            file_rows += 1
                    except ValueError:
                        pass
        return {"input": str(image), "input_sha256": sha256(image),
                "firmware_file_rows_at_or_above_0x20000": file_rows,
                "modules": modules}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", type=Path, default=Path("tools/uefi/uefiextract"))
    parser.add_argument("images", nargs="+", help="label=path pairs")
    args = parser.parse_args()
    tool = args.tool.resolve()
    out = {}
    for pair in args.images:
        label, sep, value = pair.partition("=")
        if not sep or not label or not value:
            parser.error(f"expected label=path, got {pair!r}")
        image = Path(value).resolve()
        out[label] = inspect(tool, label, image)
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
