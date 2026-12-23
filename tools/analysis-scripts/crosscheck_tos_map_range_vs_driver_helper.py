#!/usr/bin/env python3
"""Offline cross-check of DRIVER_ENTRIES SVC 0x7d arguments vs TOS SVC map validator."""
from pathlib import Path
import hashlib, struct

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    {
        "name": "4700S C06-C09 / PSP TOS 0.20.0.A",
        "driver": ROOT / "disassembly/driver-entries-analysis/4700s-c0a-le.instructions.tsv",
        "driver_blob": ROOT / "extracted/psp/4700s-c0a--C0A/DRIVER_ENTRIES~0x28_0.20.0.B",
        "driver_body_offset": 0x100,
        "driver_function": 0x11544,
        "tos": ROOT / "disassembly/psp-trusted-os-4700s/PSP_FW_TRUSTED_OS~0x2_0.20.0.A.body.bin",
        "tos_listing": ROOT / "disassembly/psp-trusted-os-4700s/4700s-psptos-a.instructions.tsv",
        "dispatch_index": 0x45e0,
        "handler": 0x4d5a,
        "handler_call": 0x4d5e,
        "validator": 0x2f24,
        "driver_start": 0x11548,
        "driver_end": 0x11560,
    },
    {
        "name": "4700S C0A / PSP TOS 0.20.0.B",
        "driver": ROOT / "disassembly/driver-entries-analysis/4700s-c0a-le.instructions.tsv",
        "driver_blob": ROOT / "extracted/psp/4700s-c0a--C0A/DRIVER_ENTRIES~0x28_0.20.0.B",
        "driver_body_offset": 0x100,
        "driver_function": 0x11544,
        "tos": ROOT / "disassembly/psp-trusted-os-4700s/PSP_FW_TRUSTED_OS~0x2_0.20.0.B.body.bin",
        "dispatch_index": 0x46e0,
        "handler": 0x4e78,
        "handler_call": 0x4e7c,
        "validator": 0x2fe4,
        "tos_listing": ROOT / "disassembly/psp-trusted-os-4700s/4700s-psptos.instructions.tsv",
        "driver_start": 0x11548,
        "driver_end": 0x11560,
    },
    {
        "name": "BC-250 P5 / PSP TOS 0.1C.0.3",
        "driver": ROOT / "disassembly/driver-entries-analysis/bc-p5-le.instructions.tsv",
        "driver_blob": ROOT / "extracted/psp/bc250-5-00-bin-67dafef3d4bc6622705322--BC250_5.00.bin/DRIVER_ENTRIES~0x28_0.1C.0.3",
        "driver_body_offset": 0x100,
        "driver_function": 0x118e8,
        "tos": ROOT / "disassembly/psp-trusted-os-bc250/PSP_FW_TRUSTED_OS~0x2_0.1C.0.3.body.bin",
        "dispatch_index": 0x46e0,
        "handler": 0x4e74,
        "handler_call": 0x4e78,
        "validator": 0x2fec,
        "tos_listing": ROOT / "disassembly/psp-trusted-os-bc250/bc250-psptos.instructions.tsv",
        "driver_start": 0x118ec,
        "driver_end": 0x11904,
    },
]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def instruction_lines(path, start, end):
    rows = []
    for line in path.read_text().splitlines():
        try:
            address = int(line.split("\t", 1)[0], 16)
        except (ValueError, IndexError):
            continue
        if start <= address <= end:
            rows.append(line)
    return rows

for c in CASES:
    body = c["tos"].read_bytes()
    entry_off = c["dispatch_index"] + (0x7d - 0x51) * 4
    relative = struct.unpack_from("<I", body, entry_off)[0]
    target = c["dispatch_index"] + relative
    assert target == c["handler"], (hex(target), hex(c["handler"]))
    print(f"[{c['name']}]")
    print(f"TOS sha256: {sha(c['tos'])}")
    driver_raw = c["driver_blob"].read_bytes()[c["driver_body_offset"]:]
    pointer = struct.pack("<I", c["driver_function"] | 1)
    pointer_hits = [i for i in range(len(driver_raw)) if driver_raw.startswith(pointer, i)]
    helper_target = f"bl 0x{c['driver_function']:08x}"
    direct_calls = [line for line in c["driver"].read_text().splitlines() if helper_target in line]
    assert len(direct_calls) == 3, (len(direct_calls), helper_target)
    assert not pointer_hits, pointer_hits
    print(f"DRIVER_ENTRIES body sha256: {hashlib.sha256(driver_raw).hexdigest()}")
    print(f"Direct BL calls to helper: {len(direct_calls)}; exact Thumb-pointer literal hits in body: {len(pointer_hits)} (bounded raw scan)")
    print(f"SVC 0x7d table entry: body+0x{entry_off:x} = 0x{relative:x}; dispatch target 0x{target:x}")
    print(f"Dispatch route starts at 0x{target:x}; its BL at 0x{c['handler_call']:x} calls validator 0x{c['validator']:x}")
    call_rows = instruction_lines(c["tos_listing"], c["handler_call"], c["handler_call"])
    expected_call = f"bl 0x{c['validator']:08x}"
    assert call_rows and expected_call in call_rows[0], (call_rows, expected_call)
    print("DRIVER_ENTRIES SVC #0x7d call context:")
    for line in instruction_lines(c["driver"], c["driver_start"], c["driver_end"]):
        print("  " + line)
    print("Validator instructions (range guards):")
    for line in instruction_lines(c["tos_listing"], c["validator"], c["validator"] + 0x36):
        print("  " + line)
    print(f"For 0x03b10700 + 0x20, unsigned compare 0x03b10700 >= 0x03a00000 takes the high-range mapping branch; it is not rejected by that check.")
    print(f"Returned mapped VA formula: 0x01000000 + (slot << 20) + 0x10700; one 1 MiB slot is needed.")
    print()
