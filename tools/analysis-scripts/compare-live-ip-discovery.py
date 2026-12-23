#!/usr/bin/env python3
"""Compare AMDGPU read-only ip_discovery sysfs records with parser JSON."""
import argparse
import json
from pathlib import Path

ATTRS = ("hw_id", "num_instance", "major", "minor", "revision", "harvest", "num_base_addresses", "base_addr")

def parse_sysfs(root: Path):
    records = {}
    for die_dir in sorted((root / "die").glob("*")):
        try:
            die = int(die_dir.name)
        except ValueError:
            continue
        for hw_dir in die_dir.iterdir():
            if not hw_dir.is_dir():
                continue
            for inst_dir in hw_dir.iterdir():
                if not inst_dir.is_dir() or not (inst_dir / "hw_id").is_file():
                    continue
                try:
                    vals = {k: (inst_dir / k).read_text().strip() for k in ATTRS}
                    hwid = int(vals["hw_id"], 0)
                    inst = int(vals["num_instance"], 0)
                    bases = [x.strip().lower() for x in vals["base_addr"].splitlines() if x.strip()]
                    rec = {"die": die, "hw_id": hwid, "instance": inst,
                           "major": int(vals["major"], 0), "minor": int(vals["minor"], 0),
                           "revision": int(vals["revision"], 0),
                           "harvest": int(vals["harvest"], 0),
                           "base_count": int(vals["num_base_addresses"], 0),
                           "bases": bases}
                except (OSError, ValueError) as exc:
                    raise ValueError(f"cannot parse {inst_dir}: {exc}") from exc
                key = (die, hwid, inst)
                if key in records and records[key] != rec:
                    raise ValueError(f"numeric/named aliases disagree for {key}")
                records[key] = rec
    return records

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("sysfs_root", type=Path, help="read-only ip_discovery directory, e.g. /sys/bus/pci/devices/0000:01:00.0/ip_discovery")
    ap.add_argument("parsed_json", type=Path, help="output of parse-amd-ip-discovery.py")
    ap.add_argument("--tsv", type=Path, help="optional normalized sysfs snapshot destination")
    a = ap.parse_args()
    expected_json = json.loads(a.parsed_json.read_text())
    expected = {(x["die"], x["hw_id"], x["instance"]): {
        "die": x["die"], "hw_id": x["hw_id"], "instance": x["instance"],
        "major": int(x["version"].split(".")[0]), "minor": int(x["version"].split(".")[1]),
        "revision": int(x["version"].split(".")[2]), "harvest": x["harvest"],
        "base_count": x["base_count"], "bases": [v.lower() for v in x["bases"]]
    } for x in expected_json["ips"]}
    actual = parse_sysfs(a.sysfs_root)
    print(f"firmware records={len(expected)} live sysfs records={len(actual)}")
    all_keys = sorted(set(expected) | set(actual))
    mismatches = 0
    lines = ["die\thw_id\tinstance\tmajor\tminor\trevision\tharvest\tbase_count\tbases"]
    for key in all_keys:
        e, got = expected.get(key), actual.get(key)
        if e != got:
            mismatches += 1
            print(f"MISMATCH {key}: firmware={e} live={got}")
        if got:
            lines.append("\t".join(map(str, [got["die"], got["hw_id"], got["instance"], got["major"], got["minor"], got["revision"], got["harvest"], got["base_count"], ",".join(got["bases"])])))
    if a.tsv:
        a.tsv.parent.mkdir(parents=True, exist_ok=True)
        a.tsv.write_text("\n".join(lines) + "\n")
    if not mismatches:
        print("MATCH: every discovered IP record, version, harvest nibble and base address matches")
    else:
        raise SystemExit(1)

if __name__ == "__main__": main()
