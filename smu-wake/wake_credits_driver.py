#!/usr/bin/env python3
"""Run the verified C03 wake path, then leave the gate open for driver bind."""

from __future__ import annotations

from pathlib import Path
import sys
import time

_BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(_BASE))
sys.path.insert(0, str(_BASE / "scripts"))

from bc250_smu import Bc250Smu  # type: ignore  # noqa: E402
import run_c03_runtime_unlock as runner  # type: ignore  # noqa: E402


def read32(smu: Bc250Smu, address: int) -> int:
    status, value = smu.sec_smn_read32(address)
    if status != 1:
        raise RuntimeError(f"read {address:#x}: status {status:#x}")
    return value


def write32(smu: Bc250Smu, address: int, value: int, verify: bool = True) -> int:
    smu.sec_set_smn_write_addr(address)
    status, _ = smu.sec_smn_write32(value)
    if status != 1:
        raise RuntimeError(f"write {address:#x}: status {status:#x}")
    readback = read32(smu, address)
    print(f"write {address:#x} {value:#x} readback {readback:#x}", flush=True)
    if verify and readback != value:
        raise RuntimeError(f"verify {address:#x}: got {readback:#x}, wanted {value:#x}")
    return readback


def read_modify_write(
    smu: Bc250Smu, address: int, mask: int, shift: int, value: int
) -> None:
    old = read32(smu, address)
    updated = (old & ~mask) | ((value << shift) & mask)
    write32(smu, address, updated, verify=False)


def open_gate(smu: Bc250Smu) -> None:
    status, value = smu.sec_smn_read32(runner.SECURE_PROBE_ADDRESS)
    print(f"initial gate status={status:#x} value={value:#x}", flush=True)
    if status == 1:
        return
    unlocker = runner.C03VolatileUnlocker(smu)
    unlocker.snapshot_ring_state()
    dead_zone, _ = unlocker.discover_dead_zone()
    unlocker.saved["chosen_dead_zone"] = dead_zone
    virtual, physical = runner.allocate_page()
    unlocker.saved["virtual_dma_page"] = virtual
    unlocker.stage_and_transfer(physical)
    time.sleep(0.2)
    status, value = smu.sec_smn_read32(runner.SECURE_PROBE_ADDRESS)
    print(f"gate status={status:#x} value={value:#x}", flush=True)
    if status != 1:
        raise RuntimeError("gate did not open")


def wake(smu: Bc250Smu) -> None:
    status, result = smu.send_message(3, 0x1B, [3], check_status=False)
    print(f"stock Q3 0x1B: status={status:#x} result={result:#x}", flush=True)
    if status != 1:
        raise RuntimeError(f"Q3 0x1B failed: {status:#x}")

    for address in (
        0x0900B004,
        0x0900B008,
        0x0900B00C,
        0x0900B034,
        0x0900B2E0,
    ):
        print(f"before {address:#x} {read32(smu, address):#x}", flush=True)

    write32(smu, 0x0900B00C, 0x75767570)
    request = read32(smu, 0x0900B034)
    ack = write32(smu, 0x0900B034, request | 1, verify=False)
    if not ack & 2:
        raise RuntimeError(f"hardware acknowledgement missing: {ack:#x}")
    print(f"handshake ack {ack:#x}", flush=True)

    write32(smu, 0x0900B004, 1)
    write32(smu, 0x0900B008, 1)
    write32(smu, 0x0900B2E0, 0xF)

    high = read32(smu, 0x0115AC1C)
    low = read32(smu, 0x0115AC20)
    low_plus = low + 2
    high_plus = high + (1 if low_plus > 0xFFFFFFFF else 0)
    print(f"golden TSC {high:#x}:{low:#x}", flush=True)
    write32(smu, 0x0113EDE4, low_plus & 0xFFFFFFFF, verify=False)
    write32(smu, 0x0113EDE8, high_plus, verify=False)

    for target in range(16):
        write32(smu, 0x01130800, target)
        for address, mask, shift, value in (
            (0x01109DCC, 0x7F000000, 24, 0),
            (0x01109DD4, 0x7F000000, 24, 1),
            (0x01109DD8, 0x3F800000, 23, 2),
        ):
            old = read32(smu, address)
            updated = (old & ~mask) | ((value << shift) & mask)
            write32(smu, address, updated, verify=False)
        print(f"credit target {target} complete", flush=True)
    print(
        "final regs "
        f"0x0900b034={read32(smu, 0x0900B034):#x} "
        f"alive={smu.alive()}",
        flush=True,
    )


def main() -> int:
    smu = Bc250Smu(timeout=120.0)
    for queue in range(5):
        smu._get_queue(queue)._timeout = 120.0
    open_gate(smu)
    wake(smu)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
