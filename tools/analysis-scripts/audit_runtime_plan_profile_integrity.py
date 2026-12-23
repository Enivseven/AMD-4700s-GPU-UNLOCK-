#!/usr/bin/env python3
"""Read-only consistency audit for archived 4700S/BC runtime plan JSON.

Checks local body hashes, hook preimage bytes, and address arithmetic. It does
not interpret plans as commands, access hardware, or validate runtime safety.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN_DIR = ROOT / "extracted/patch-candidates/generic-psp-smn-runtime-unlock"


def main() -> None:
    plans = sorted(PLAN_DIR.glob("*_exploit_plan.json"))
    if not plans:
        raise SystemExit("no plan JSON files found")
    failures: list[str] = []
    print("profile\tbody_sha256\tbody_size\thook_preimage\tring_math\tgate_math")
    for plan_path in plans:
        data = json.loads(plan_path.read_text())
        profile = data["profile"]
        body_path = ROOT / profile["source_body"]
        if not body_path.is_file():
            failures.append(f"{plan_path.name}: missing body {profile['source_body']}")
            continue
        body = body_path.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        hash_ok = digest == profile["source_body_sha256"]
        hook = profile["hook_address"]
        hook_bytes = body[hook:hook + len(profile["hook_original"])].hex()
        hook_ok = hook_bytes == bytes(profile["hook_original"]).hex()
        ring_base = profile["ring_base"]
        ring_index = profile["ring_pointer_slot"]
        table_ptr = profile["tr_table_ptr"]
        ring_target = ring_base + ring_index * 16
        ring_ok = ring_target == table_ptr - 4 == data["derived"]["fake_ring_entry"]
        gate_ok = profile["debug_gate"] - 4 == data["derived"]["new_entry_address"]
        print(f"{profile['name']}\t{digest}\t{len(body)}\t{hook_bytes}:{'OK' if hook_ok else 'FAIL'}\t{hex(ring_target)}:{'OK' if ring_ok else 'FAIL'}\t{hex(profile['debug_gate']-4)}:{'OK' if gate_ok else 'FAIL'}")
        if not hash_ok:
            failures.append(f"{plan_path.name}: local body hash does not match profile")
        if len(body) != 0x40000:
            failures.append(f"{plan_path.name}: unexpected body length {len(body):#x}")
        if not hook_ok:
            failures.append(f"{plan_path.name}: hook preimage mismatch at {hook:#x}")
        if not ring_ok:
            failures.append(f"{plan_path.name}: ring/table-pointer arithmetic mismatch")
        if not gate_ok:
            failures.append(f"{plan_path.name}: gate/entry arithmetic mismatch")
    if failures:
        print("FAILURES:")
        print("\n".join(failures))
        raise SystemExit(1)
    print(f"PASS: {len(plans)} local static profiles; runtime behavior remains unverified")


if __name__ == "__main__":
    main()
