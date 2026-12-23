#!/usr/bin/env python3
"""Regression checks for the offline PSP/SMU unlock planner."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
import subprocess


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from psp_smu_unlock_framework import (  # noqa: E402
    PROFILES,
    MailboxStreamBuilder,
    build,
    combine_intel_hex,
    load_candidate_bundle,
    solve_dead_zone,
    expand_credit_setup,
)


class UnlockPlannerTests(unittest.TestCase):
    def test_all_profiles_derive_index_243(self) -> None:
        for name, profile in PROFILES.items():
            with self.subTest(profile=name):
                self.assertEqual(profile.ring_index, 243)
                self.assertEqual(profile.ring_target + 4, profile.tr_table_ptr)
                self.assertFalse(profile.validate())

    def test_c03_profile_has_native_scan_floor(self) -> None:
        self.assertEqual(PROFILES["c03"].deadzone_lower_bound, 0x3104)
        self.assertEqual(PROFILES["bc3"].deadzone_lower_bound, 0x3054)

    def test_credit_setup_expands_to_64_concrete_transactions(self) -> None:
        transactions = expand_credit_setup()
        self.assertEqual(len(transactions), 64)
        for index in range(16):
            selector = transactions[index * 4]
            self.assertEqual(selector["address"], 0x01130800)
            self.assertEqual(selector["value"], index)
            first, second, third = transactions[index * 4 + 1:index * 4 + 4]
            self.assertEqual((first["address"], first["value"]), (0x01109DCC, 0))
            self.assertEqual((second["address"], second["value"]), (0x01109DD4, 1))
            self.assertEqual((third["address"], third["value"]), (0x01109DD8, 2))
            self.assertEqual(third["mask_literal"], 0x3F800000)

    def test_c03_plan_embeds_expanded_credit_transactions(self) -> None:
        plan = build("c03", mock=False)
        self.assertEqual(len(plan["expanded_credit_transactions"]), 64)

    def test_c03_third_credit_address_is_resolved(self) -> None:
        plan = build("c03", mock=False)
        credit_phase = plan["gpu_transition_targets"][-1]
        address = credit_phase["iteration_transactions"][-1]["address"]
        self.assertEqual(address, 0x01109DD8)
        self.assertEqual(address & 3, 0)

    def test_c03_pre_handshake_helpers_are_mapped(self) -> None:
        plan = build("c03", mock=False)
        prepare = plan["gpu_transition_targets"][0]
        equivalents = prepare["c03_equivalents"]
        self.assertEqual(equivalents["0x024594"]["helper"], 0x023A44)
        self.assertEqual(equivalents["0x024878"]["helper"], 0x023D28)
        self.assertEqual(equivalents["0x023A64"]["helper"], 0x022F14)
        calls = {item["helper"]: item for item in prepare["calls"]}
        self.assertEqual(calls[0x023A44]["equivalent_to"], 0x024594)
        self.assertEqual(calls[0x023D28]["equivalent_to"], 0x024878)
        self.assertEqual(calls[0x022F14]["src_address"], "C03_ARGUMENT_SOURCE_UNRESOLVED")

    def test_c03_prep_mapping_audit_is_reproducible(self) -> None:
        repository = HERE.parent
        subprocess.run(
            [sys.executable, str(repository / "scripts/audit_c03_prep_helper_mapping.py")],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        report = (repository / "logs/xtensa/c03-prep-helper-mapping-audit-2026-12-14.md").read_text()
        for address in ("0x24594", "0x23a44", "0x24878", "0x23d28", "0x23a64", "0x22f14"):
            self.assertIn(address, report)
        self.assertIn("exact", report)
        self.assertIn("Do not copy the BC root/address expression into C03.", report)

    def test_round_trip_builds_without_touching_hardware(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory)
            plan = build("c03", mock=True)
            destination = output / "plan.json"
            destination.write_text(json.dumps(plan, indent=2) + "\n")
            restored = json.loads(destination.read_text())
            self.assertEqual(restored["execution_mode"], "planner/dry-run only; no hardware operations")

    def test_c03_runtime_segment_record_checksums(self) -> None:
        segments = load_candidate_bundle()
        text = combine_intel_hex(segments)
        records = [line for line in text.splitlines() if line.startswith(":")]
        self.assertGreaterEqual(len(records), 8)
        for record in records:
            raw = bytes.fromhex(record[1:])
            self.assertEqual(sum(raw) & 0xFF, 0)

    def test_stream_models_upstream_ring_bug(self) -> None:
        builder = MailboxStreamBuilder(PROFILES["bc3"])
        builder.overwrite_transfer_table_pointer(0x7B1C)
        operations = builder.operations
        self.assertEqual(len(operations), 32)
        self.assertEqual(builder.subqueue4_cursor, 2)
        self.assertEqual(operations[30]["arguments"][0], 243)
        self.assertEqual(operations[31]["arguments"], [0, 0, 0x7B1C, 0x01000001])
        builder.overwrite_transfer_table_pointer(0x7B20)
        self.assertEqual(len(builder.operations), 62)
        self.assertEqual(builder.operations[60]["arguments"][0], 243)
        self.assertEqual(builder.operations[61]["arguments"], [0, 0, 0x7B20, 0x01000001])

    def test_dead_zone_solver_prefers_highest_chunk(self) -> None:
        low = bytes(72)
        high = bytes(72)
        self.assertEqual(solve_dead_zone({0x7A64: low, 0x7AAC: high}), 0x7AD4)

    def test_dead_zone_solver_requires_full_span(self) -> None:
        corrupt = bytearray(72)
        corrupt[0x1F] = 1
        with self.assertRaises(ValueError):
            solve_dead_zone({0x7AAC: bytes(corrupt)})

    def test_dead_zone_solver_requires_contiguous_lattice(self) -> None:
        with self.assertRaisesRegex(ValueError, "72-byte reads"):
            solve_dead_zone({0x3000: bytes(72), 0x7AAC: bytes(72)})


if __name__ == "__main__":
    unittest.main()
