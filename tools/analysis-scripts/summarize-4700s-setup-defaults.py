#!/usr/bin/env python3
"""Report selected bytes in the UEFIExtract StdDefaults Setup variable."""
import argparse
import hashlib
from pathlib import Path

SETUP_GUID = "EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9"


def locate(path):
    path = Path(path)
    if path.is_file():
        return path
    matches = [
        p for p in path.rglob("body.bin")
        if p.parent.name == "0 Setup"
        and any("NVAR store" in part for part in p.parts)
        and any("StdDefaults" in part for part in p.parts)
    ]
    if len(matches) != 1:
        raise ValueError(f"{path}: expected one NVAR StdDefaults Setup body, found {len(matches)}")
    return matches[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="+", help="UEFIExtract dump directories or Setup body.bin files")
    ns = ap.parse_args()
    print("input\tbody_sha256\tbody_bytes\tsetup_var_guid\tsetup_var_size\tpss_support_0xf3\tpstate_default_0xf4\tquestion_0xff_0xfb\tpstate_form_suppressed_at_standard_default")
    for arg in ns.inputs:
        path = locate(Path(arg))
        data = path.read_bytes()
        if len(data) <= 0xFB:
            raise ValueError(f"{path}: Setup variable body too short ({len(data)} bytes)")
        qid_ff = data[0xFB]
        print("\t".join(map(str, (
            arg,
            hashlib.sha256(data).hexdigest(),
            len(data),
            SETUP_GUID,
            f"0x{len(data):x}",
            f"0x{data[0xF3]:02x}",
            f"0x{data[0xF4]:02x}",
            f"0x{qid_ff:02x}",
            "yes" if qid_ff == 1 else "no",
        ))))


if __name__ == "__main__":
    main()
