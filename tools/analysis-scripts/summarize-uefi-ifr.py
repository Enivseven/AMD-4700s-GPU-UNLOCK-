#!/usr/bin/env python3
"""Summarize forms and controls from IFRExtractor-RS text output."""
import argparse
import hashlib
import re
from pathlib import Path

FORM = re.compile(r"^\s*Form FormId: 0x([0-9A-Fa-f]+),")
CONTROL = re.compile(
    r"^\s*(?:OneOf|Numeric|CheckBox|String|OrderedList|Password|Date|Time|Action|ResetButton) Prompt:"
)
REF = re.compile(r"^\s*Ref Prompt:")


def summarize(path, gfx_form):
    lines = Path(path).read_text(errors="replace").splitlines()
    forms = sum(FORM.match(line) is not None for line in lines)
    controls = sum(CONTROL.match(line) is not None for line in lines)
    refs = sum(REF.match(line) is not None for line in lines)
    false_ops = sum(line.strip() == "False" for line in lines)

    in_gfx = False
    gfx_seen = False
    gfx_controls = 0
    for line in lines:
        match = FORM.match(line)
        if match:
            if in_gfx:
                break
            in_gfx = int(match.group(1), 16) == gfx_form
            gfx_seen |= in_gfx
            continue
        if in_gfx and CONTROL.match(line):
            gfx_controls += 1

    return {
        "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "forms": forms,
        "controls": controls,
        "refs": refs,
        "false_ops": false_ops,
        "gfx_form_present": int(gfx_seen),
        "gfx_form_controls": gfx_controls,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gfx-form", type=lambda s: int(s, 0), default=0x274F)
    ap.add_argument("files", nargs="+")
    ns = ap.parse_args()
    print("file\tsha256\tforms\tcontrols\trefs\tfalse_ops\tgfx_form_present\tgfx_form_controls")
    for name in ns.files:
        row = summarize(name, ns.gfx_form)
        print(name + "\t" + "\t".join(str(row[k]) for k in (
            "sha256", "forms", "controls", "refs", "false_ops",
            "gfx_form_present", "gfx_form_controls")))


if __name__ == "__main__":
    main()
