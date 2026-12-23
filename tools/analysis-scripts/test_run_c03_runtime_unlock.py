#!/usr/bin/env python3
"""Regression tests for the guarded C03 runtime-unlock runner."""

from __future__ import annotations

import json
import hashlib
import sys
import struct
import unittest
import subprocess
import csv
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from run_c03_runtime_unlock import (  # noqa: E402
    C03VolatileUnlocker,
    GuardedRunnerError,
    CONFIRMATION,
    DEBUG_GATE,
    LOWER_BOUND_CANDIDATE,
    RING_INDEX,
    RING_BASE,
    RING_REGION_LENGTH,
    TRANSFER_POINTER,
    PAYLOAD_FUNCTION,
    C03_PRECONFIG_FIRST,
    C03_PRECONFIG_SECOND,
    LOOPBACK_MAGIC_ARG,
    LOOPBACK_EXPECTED_RESULT,
    LOOPBACK_PROBE_PATH,
    MAGIC_RETURN_MAGIC,
    MAGIC_RETURN_PATH,
    host_credit_transactions,
    insert_bits,
    choose_dead_zone,
    fake_transfer_table,
    ring_pointer_arm,
    stream_pointer_takeover,
)


class FakeVolatileSmu:
    def __init__(self) -> None:
        self.memory = bytearray(0x20000)
        self.selected_write_address = 0
        self.smn_space = bytearray(0x9130808)
        self.smn_write_target = 0

    def alive(self) -> bool:
        return True

    def smu_read(self, address: int, words: int) -> bytes:
        return bytes(self.memory[address:address + words * 4])

    def smu_read_bytes(self, address: int, size: int) -> bytes:
        return bytes(self.memory[address:address + size])

    def smu_write_bytes(self, address: int, data: bytes) -> None:
        self.memory[address:address + len(data)] = data

    def sec_set_write_ptr(self, address: int) -> None:
        self.selected_write_address = address

    def sec_smn_read32(self, address: int) -> tuple[int, int]:
        return 1, 0

    def sec_write_through32(self, value: int) -> None:
        self.memory[self.selected_write_address:self.selected_write_address + 4] = value.to_bytes(4, "little")

    def sec_set_smn_write_addr(self, address: int) -> None:
        self.smn_write_target = address

    def sec_smn_write32(self, value: int) -> None:
        self.smn_space[self.smn_write_target:self.smn_write_target + 4] = value.to_bytes(4, "little")

    def smn_read32(self, address: int) -> int:
        return int.from_bytes(self.smn_space[address:address + 4], "little")

    def smn_write32(self, address: int, value: int) -> None:
        self.sec_set_smn_write_addr(address)
        self.sec_smn_write32(value)

    def send_message(self, queue: int, message: int, args=(), check_status: bool = True) -> tuple[int, int]:
        if (queue, message) != (3, 0x22):
            raise AssertionError("test only models the RPC trigger")
        function, argument = struct.unpack("<II", self.memory[0x12080:0x12088])
        if function not in (PAYLOAD_FUNCTION, C03_PRECONFIG_FIRST, C03_PRECONFIG_SECOND):
            return 0xFE, 0
        payload_here = bytes(self.memory[PAYLOAD_FUNCTION:PAYLOAD_FUNCTION + 6])
        valid_payloads = {bytes.fromhex("1DF0"), bytes.fromhex("A802A9021DF0")}
        if function == PAYLOAD_FUNCTION and payload_here not in {p.ljust(6, b'\x00') for p in valid_payloads}:
            return 0xFE, 0
        result = argument
        self.memory[0x12080 + 0x18:0x12080 + 0x1C] = result.to_bytes(4, "little")
        return 1, 0


class VolatileCleanupStateTests(unittest.TestCase):
    def test_loopback_invocation_checks_status_and_restores_scratch(self) -> None:
        fake = FakeVolatileSmu()
        fake.memory[0x1BA62:0x1BA65] = bytes.fromhex("AD02B2")
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        unlocker.install_runtime_code_if_requested("loopback")
        scratch_before = bytes.fromhex("00112233445566778899aabbccddeeff") + bytes(16)
        fake.memory[0x12080:0x120A0] = scratch_before

        evidence = unlocker.invoke_payload(LOOPBACK_MAGIC_ARG)

        self.assertEqual(int(evidence["status"], 16), 1)
        self.assertEqual(int(evidence["result"], 16), LOOPBACK_EXPECTED_RESULT)
        self.assertEqual(int(evidence["response_argument"], 16), 0)
        self.assertTrue(evidence["scratch_restored"])
        self.assertEqual(bytes(fake.memory[0x12080:0x120A0]), scratch_before)

    def test_corrupt_stub_blocks_invocation(self) -> None:
        fake = FakeVolatileSmu()
        fake.memory[0x1BA62:0x1BA65] = bytes.fromhex("AD02B2")
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        unlocker.install_runtime_code_if_requested("loopback")
        fake.memory[0x12000] ^= 0xFF
        with self.assertRaisesRegex(Exception, "RPC stub changed"):
            unlocker.invoke_payload(LOOPBACK_MAGIC_ARG)

    def test_invocation_requires_matching_installed_payload(self) -> None:
        fake = FakeVolatileSmu()
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        with self.assertRaisesRegex(Exception, "compatible custom payload"):
            unlocker.invoke_payload(LOOPBACK_MAGIC_ARG)

    def test_live_state_snapshot_does_not_touch_saved_rollback_data(self) -> None:
        fake = FakeVolatileSmu()
        fake.memory[DEBUG_GATE:DEBUG_GATE + 4] = (0x5A5A5A5A).to_bytes(4, "little")
        fake.memory[TRANSFER_POINTER:TRANSFER_POINTER + 4] = (0x12345678).to_bytes(4, "little")
        unlocker = C03VolatileUnlocker(fake)
        unlocker.saved["important"] = "kept"

        observed = unlocker.snapshot_live_state()

        self.assertTrue(observed["alive"])
        self.assertEqual(observed["debug_gate"], "0x5a5a5a5a")
        self.assertEqual(observed["transfer_pointer"], "0x12345678")
        self.assertEqual(unlocker.saved, {"important": "kept"})

    def test_host_credit_transaction_plan_is_64_verified_steps(self) -> None:
        plan = host_credit_transactions()
        self.assertEqual(len(plan), 64)
        for index in range(16):
            selector = plan[index * 4]
            self.assertEqual(selector, {"kind": "write32", "address": 0x09130800, "value": index})
            first, second, third = plan[index * 4 + 1:index * 4 + 4]
            self.assertEqual([(item["byte"], item["offset"]) for item in (first, second, third)], [(0, 24), (1, 24), (2, 23)])
            self.assertEqual(third["mask"], 0x3F800000)

    def test_insert_bits_composes_expected_masks(self) -> None:
        self.assertEqual(insert_bits(0xAABBCCDD, 1, 24, 0x7F000000), 0x81BBCCDD)
        self.assertEqual(insert_bits(0xAABBCCDD, 2, 23, 0x3F800000), 0x813BCCDD)

    def test_host_credit_loop_executes_and_verifies(self) -> None:
        fake = FakeVolatileSmu()
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        unlocker.saved["gate_opened"] = True

        evidence = unlocker.execute_host_credit_loop()

        self.assertEqual(evidence["verified_transactions"], 64)
        self.assertEqual(fake.smn_space[0x9130800], 15)

    def test_host_credit_loop_requires_opened_gate(self) -> None:
        unlocker = C03VolatileUnlocker(FakeVolatileSmu())
        with self.assertRaisesRegex(Exception, "opened secure write path"):
            unlocker.execute_host_credit_loop()

    def test_host_credit_loop_aborts_on_verify_mismatch(self) -> None:
        fake = FakeVolatileSmu()
        real_write = fake.sec_smn_write32
        dropped = {"armed": True}

        def drop_next_real_write(value: int) -> None:
            real_write(value)
            if dropped["armed"]:
                dropped["armed"] = False
                fake.sec_smn_write32 = lambda ignored_value: None

        fake.sec_smn_write32 = drop_next_real_write
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        unlocker.saved["gate_opened"] = True
        with self.assertRaisesRegex(Exception, "credit verify failed"):
            unlocker.execute_host_credit_loop()

    def test_preconfig_abi_audit_is_reproducible(self) -> None:
        repository = HERE.parent
        subprocess.run(
            [sys.executable, str(repository / "scripts/audit_c03_preconfig_abi.py")],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        report = (repository / "logs/xtensa/c03-preconfig-abi-audit-2026-12-14.md").read_text()
        for address in ("0x23a44", "0x23d28", "0x22f14", "0x2a265"):
            self.assertIn(address, report)
        self.assertIn("valid zero-argument RPC calls", report)
        self.assertIn("supply selector 25 plus an explicit dword value", report)

    def test_preconfig_installs_no_custom_payload_and_calls_allowed_helpers(self) -> None:
        fake = FakeVolatileSmu()
        fake.memory[0x1BA62:0x1BA65] = bytes.fromhex("AD02B2")
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        fake.memory[PAYLOAD_FUNCTION:PAYLOAD_FUNCTION + 4] = b"\x11\x22\x33\x44"
        unlocker.install_runtime_code_if_requested("preconfig")
        self.assertEqual(bytes(fake.memory[PAYLOAD_FUNCTION:PAYLOAD_FUNCTION + 4]), b"\x11\x22\x33\x44")

        first = unlocker.invoke_native_preconfig_step(C03_PRECONFIG_FIRST)
        second = unlocker.invoke_native_preconfig_step(C03_PRECONFIG_SECOND)
        self.assertEqual(first["result"], "0x0")
        self.assertEqual(second["result"], "0x0")
        self.assertEqual(int(first["status"], 16), 1)
        with self.assertRaisesRegex(Exception, "allow-list"):
            unlocker.invoke_native_preconfig_step(0xDEADBEEF)

    def test_restore_stock_like_state_repairs_every_mutated_region(self) -> None:
        fake = FakeVolatileSmu()
        ring = bytes(((index * 7 + 3) & 0xFF for index in range(RING_REGION_LENGTH)))
        fake.memory[RING_BASE:RING_BASE + RING_REGION_LENGTH] = ring
        fake.memory[TRANSFER_POINTER:TRANSFER_POINTER + 4] = (0xABCDEF01).to_bytes(4, "little")
        fake.memory[DEBUG_GATE:DEBUG_GATE + 4] = (0x12345678).to_bytes(4, "little")

        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        unlocker.snapshot_ring_state()

        fake.memory[RING_BASE:RING_BASE + RING_REGION_LENGTH] = b"\xEE" * RING_REGION_LENGTH
        fake.memory[TRANSFER_POINTER:TRANSFER_POINTER + 4] = b"\xBB\xBB\xBB\xBB"
        fake.memory[DEBUG_GATE:DEBUG_GATE + 4] = b"\x00\x00\x00\x00"
        unlocker.saved["gate_opened"] = True
        mutated_regions = {
            "stub_before": b"\xA1" * 72,
            "hook_before": b"\xAD\x02\xB2",
            "payload_before": b"\xC3" * 32,
        }
        unlocker.saved.update(mutated_regions)
        fake.memory[0x12000:0x12048] = b"\x55" * 72
        fake.memory[0x1BA62:0x1BA65] = b"\x86\x66\xD9"
        fake.memory[0x12100:0x12120] = b"\x77" * 32

        unlocker.restore_stock_like_state()

        self.assertEqual(bytes(fake.memory[RING_BASE:RING_BASE + RING_REGION_LENGTH]), ring)
        self.assertEqual(unlocker.subqueue4_cursor, ring[0x78C])
        self.assertEqual(bytes(fake.memory[TRANSFER_POINTER:TRANSFER_POINTER + 4]), (0xABCDEF01).to_bytes(4, "little"))
        self.assertEqual(bytes(fake.memory[DEBUG_GATE:DEBUG_GATE + 4]), (0x12345678).to_bytes(4, "little"))
        self.assertEqual(bytes(fake.memory[0x12000:0x12048]), mutated_regions["stub_before"])
        self.assertEqual(bytes(fake.memory[0x1BA62:0x1BA65]), mutated_regions["hook_before"])
        self.assertEqual(bytes(fake.memory[0x12100:0x12120]), mutated_regions["payload_before"])


class RunnerContractTests(unittest.TestCase):
    def test_confirmation_blocks_accidental_execution(self) -> None:
        self.assertEqual(CONFIRMATION, "RUN-C03-VOLATILE-NOT-FLASHABLE")

    def test_ring_region_covers_slots_and_counters(self) -> None:
        self.assertEqual(RING_REGION_LENGTH, 0x790)
        self.assertEqual(RING_REGION_LENGTH % 4, 0)

    def test_fresh_ring_stream_has_correct_geometry(self) -> None:
        stream = stream_pointer_takeover(0x7ACC)
        self.assertEqual(len(stream), 32)
        self.assertTrue(all(entry == [0, 0, 0, 0x01000004] for entry in stream[:30]))
        self.assertEqual(stream[30], [RING_INDEX, 0, 0, 0x01000004])
        self.assertEqual(stream[31], [0, 0, 0x7ACC, 0x01000001])

    def test_ring_entry_validator_rejects_bad_selectors(self) -> None:
        with self.assertRaises(ValueError):
            ring_pointer_arm([0, 0, 0x7ACC, 0x01000002])
        with self.assertRaises(ValueError):
            ring_pointer_arm([0, 0, 0x7ACC, 0x02000001])

    def test_dead_zone_selector_is_chunk_and_offset_ordered(self) -> None:
        high = bytes(72)
        low = bytes(72)
        self.assertEqual(choose_dead_zone({0x7A64: low, 0x7AAC: high}), 0x7AD4)
        corrupted = bytearray(high)
        corrupted[0x20] = 1
        self.assertEqual(choose_dead_zone({0x7A64: low, 0x7AAC: bytes(corrupted)}), 0x7AAC)

    def test_dead_zone_chunks_must_use_the_native_lattice(self) -> None:
        with self.assertRaisesRegex(GuardedRunnerError, "72-byte reads"):
            choose_dead_zone({0x5000: bytes(72), 0x7AAC: bytes(72)})

    def test_fake_table_bridges_to_c03_entry(self) -> None:
        import struct
        table = fake_transfer_table(0x7ACC)
        words = struct.unpack("<8I", table)
        self.assertEqual(words[0], 1)
        self.assertEqual(words[6] & 0xFFFF, 0x13)
        self.assertEqual((words[6] >> 16) & 0xFFFF, 3)

    def test_runner_document_is_parseable_json_schema_fixture(self) -> None:
        source = HERE / "run_c03_runtime_unlock.py"
        text = source.read_text()
        self.assertIn('"mode": "dry_run"', text)
        self.assertIn('"flash_used": False', text)

    def test_c03_scan_floor_is_native_boundary_not_bc_borrowed(self) -> None:
        self.assertEqual(LOWER_BOUND_CANDIDATE, 0x3104)

    def test_c03_scan_floor_audit_is_reproducible(self) -> None:
        repository = HERE.parent
        subprocess.run(
            [sys.executable, str(repository / "scripts/audit_c03_scan_floor.py")],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        report = (repository / "logs/xtensa/c03-scan-floor-audit-2026-12-14.md").read_text()
        self.assertIn("Derived scan floor: `0x3104`", report)
        self.assertIn("Highest legal 32-byte candidate from the gate: `0x7ad4`", report)
        self.assertIn("0x3104–0x700b", report)

    def test_loopback_probe_is_exact_two_byte_return(self) -> None:
        self.assertEqual(LOOPBACK_PROBE_PATH.read_bytes(), bytes.fromhex("1DF0"))
        self.assertEqual(LOOPBACK_MAGIC_ARG, 0xC03FA11)

    def test_magic_return_payload_echoes_argument_through_scratch(self) -> None:
        binary = MAGIC_RETURN_PATH.read_bytes()
        self.assertEqual(binary.hex(), "a802a9021df0")
        manifest = json.loads(MAGIC_RETURN_PATH.with_name("manifest.json").read_text())
        self.assertEqual(manifest["payload"]["sha256"], hashlib.sha256(binary).hexdigest())
        self.assertEqual(manifest["rpc_contract"]["expected_result"], "argument0 verbatim")

    def test_magic_return_invocation_round_trips_value(self) -> None:
        fake = FakeVolatileSmu()
        fake.memory[0x1BA62:0x1BA65] = bytes.fromhex("AD02B2")
        unlocker = C03VolatileUnlocker(fake)
        unlocker.capture_preflight()
        unlocker.install_runtime_code_if_requested("magic_return")
        scratch_before = bytes.fromhex("00112233445566778899aabbccddeeff") + bytes(16)
        fake.memory[0x12080:0x120A0] = scratch_before

        evidence = unlocker.invoke_payload(MAGIC_RETURN_MAGIC)

        self.assertEqual(int(evidence["status"], 16), 1)
        self.assertEqual(int(evidence["result"], 16), MAGIC_RETURN_MAGIC)
        self.assertEqual(bytes(fake.memory[0x12080:0x120A0]), scratch_before)

    def test_payload_encodings_exist_in_c03_listing(self) -> None:
        body = (HERE.parent / "extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin").read_bytes()
        raw_to_mnemonics: dict[bytes, set[str]] = {}
        with (HERE.parent / "logs/xtensa/c03-smu046d-body.instructions.tsv").open() as listing:
            for row in csv.reader(listing, delimiter="\t"):
                if len(row) != 3 or row[0] == "address":
                    continue
                address = int(row[0], 16)
                length = int(row[1])
                if length != 2:
                    continue
                raw = body[address:address + 2]
                raw_to_mnemonics.setdefault(raw, set()).add(row[2].split()[0])

        expected = {
            bytes.fromhex("1DF0"): "retw.n",
            bytes.fromhex("A802"): "l32i.n",
            bytes.fromhex("A902"): "s32i.n",
        }
        for raw, mnemonic in expected.items():
            with self.subTest(raw=raw.hex()):
                self.assertIn(mnemonic, raw_to_mnemonics.get(raw, set()))

    def test_magic_return_semantics_under_xtensa_call_abi(self) -> None:
        """Interpret the six bytes so pass-through is provable without hardware."""
        payload = bytes.fromhex("a802a9021df0")
        base = 0x12100
        image = bytearray(base + len(payload))
        image[base:base + len(payload)] = payload
        for argument in (MAGIC_RETURN_MAGIC, 0xDEADBEEF):
            with self.subTest(argument=hex(argument)):
                register_two = argument
                register_ten = None
                program_counter = base
                for _ in range(8):
                    instruction = bytes(image[program_counter:program_counter + 2])
                    if instruction == bytes.fromhex("a802"):
                        register_ten, program_counter = register_two, program_counter + 2
                    elif instruction == bytes.fromhex("a902"):
                        register_two, program_counter = register_ten, program_counter + 2
                    elif instruction == bytes.fromhex("1df0"):
                        break
                    else:
                        self.fail(f"unexpected encoding {instruction.hex()} at {program_counter:#x}")
                else:
                    self.fail("payload did not return")
                self.assertEqual(register_two, argument)

    def test_loopback_manifest_tracks_existing_c03_instruction(self) -> None:
        manifest = json.loads(LOOPBACK_PROBE_PATH.with_name("manifest.json").read_text())
        self.assertEqual(manifest["payload"]["bytes"], "1df0")
        self.assertEqual(
            manifest["payload"]["sha256"],
            hashlib.sha256(LOOPBACK_PROBE_PATH.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            bytes.fromhex(manifest["payload"]["bytes"]),
            LOOPBACK_PROBE_PATH.read_bytes(),
        )
        self.assertEqual(
            manifest["payload"]["sha256"],
            "741d2a67c305abb31d1064be6c7f2092891638d616b694319e079682f6063f0a",
        )
        self.assertEqual(manifest["rpc_contract"]["expected_magic"], "0xc03fa11")


if __name__ == "__main__":
    unittest.main()
