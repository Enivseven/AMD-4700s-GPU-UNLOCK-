#!/usr/bin/env python3
"""Copy HII-bearing bodies from scan-uefi-ifr.py TSV and extract their forms.

Parser failures are recorded and do not prevent extraction of later modules.
"""
import argparse
import csv
import hashlib
import pathlib
import shutil
import subprocess


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tool", required=True, help="Path to IFRExtractor-RS executable")
    ap.add_argument("--output-dir", required=True, type=pathlib.Path)
    ap.add_argument("scan_tsv", type=pathlib.Path)
    ns = ap.parse_args()
    ns.output_dir.mkdir(parents=True, exist_ok=True)
    extracted = skipped = 0
    errors = []
    with ns.scan_tsv.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            if row["status"] != "HII":
                continue
            body = pathlib.Path(row["body"])
            root_name = pathlib.Path(row["root"]).name.split("--")[0]
            module = body.parent.parent.name.replace(" ", "_")
            tag = hashlib.sha256(body.read_bytes()).hexdigest()[:12]
            staged = ns.output_dir / f"{root_name}-{module}-{tag}.bin"
            if staged.exists():
                skipped += 1
                continue
            shutil.copyfile(body, staged)
            result = subprocess.run([ns.tool, str(staged), "all"], capture_output=True, text=True)
            if result.returncode not in (0, 2):
                errors.append((str(body), str(staged), str(result.returncode), result.stderr.strip()))
                print(f"parser error for {body}: {result.stderr.strip()}")
                continue
            extracted += 1
    error_path = ns.output_dir / "parser-errors.tsv"
    with error_path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target, delimiter="\t", lineterminator="\n")
        writer.writerow(["source_body", "staged_copy", "return_code", "stderr"])
        writer.writerows(errors)
    print(f"Staged and parsed {extracted} HII-bearing bodies; skipped existing {skipped}; parser errors {len(errors)}; details: {error_path}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
