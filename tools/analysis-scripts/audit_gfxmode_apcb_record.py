#!/usr/bin/env python3
"""Read-only validation of the archived GFX-mode APCB candidate and readback.

Rebuild the recorded 11 byte edits in memory from the preserved pre-write
image, then compare against the preserved Dec 11 candidate and full-chip
readback. This script never writes a patched ROM.
"""

from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[1]
FLASH_APCB = 0xAB1000
PATCH = {
    0xAB1008: 0x8C,
    0xAB1010: 0xC7,
    0xAB1440: 0x58,
    0xAB146C: 0x24,
    0xAB1480: 0x01,
    0xAB1481: 0x6A,
    0xAB1482: 0x01,
    0xAB1484: 0x00,
    0xAB1486: 0x1F,
    0xAB1488: 0x01,
    0xAB148A: 0x01,
}
ARCHIVED_CANDIDATE_SHA256 = "46156c30774c35298935e2f9cf156b3d556893310eb5f16a4a151a3f7b141547"


def apcb_checksum_report(image: bytes, label: str) -> tuple[int, int, int]:
    apcb = image[FLASH_APCB:FLASH_APCB + 0x2000]
    length = int.from_bytes(apcb[8:12], "little")
    checksum_byte = apcb[16]
    if not 17 <= length <= len(apcb):
        raise ValueError(f"{label}: invalid APCB size field {length:#x}")
    body_sum = sum(apcb[:16] + apcb[17:length]) & 0xFF
    whole_sum = sum(apcb[:length]) & 0xFF
    print(
        f"{label}: length={length:#x}, checksum={checksum_byte:#04x}, "
        f"sum-excluding-checksum={body_sum:#04x}, whole-sum={whole_sum:#04x}"
    )
    return length, checksum_byte, whole_sum


def main() -> None:
    source_path = ROOT / "originals/recovery-dec11-pre-gfxmode.bin"
    source = source_path.read_bytes()
    if len(source) != 0x1000000:
        raise ValueError(f"unexpected source size: {len(source):#x}")

    references = [
        ("official C03", ROOT / "extracted/packages/4700s-c03/C03/C03"),
        ("official C0A", ROOT / "extracted/packages/4700s-c0a/C0A/C0A"),
        ("community image D", ROOT / "originals/community-bullo95-4700s/4700S_dump_igpu_D_cbsuma512.bin"),
        ("community image E", ROOT / "originals/community-bullo95-4700s/4700s_imgE_apcb_gnb.bin"),
    ]
    for label, path in references:
        apcb_checksum_report(path.read_bytes(), label)

    apcb_checksum_report(source, "pre-write")
    candidate = bytearray(source)
    for offset, value in PATCH.items():
        candidate[offset] = value
    candidate = bytes(candidate)
    candidate_hash = hashlib.sha256(candidate).hexdigest()
    print(f"reconstructed full-image SHA-256: {candidate_hash}")
    if candidate_hash != ARCHIVED_CANDIDATE_SHA256:
        raise SystemExit("FAIL: reconstructed bytes do not match the archived candidate hash")

    captured_candidate_path = ROOT / "captures/dec11-gfxmode/candidate.bin"
    captured_after_path = ROOT / "captures/dec11-gfxmode/after.bin"
    captured_candidate = captured_candidate_path.read_bytes()
    captured_after = captured_after_path.read_bytes()
    for label, blob in (("captured candidate", captured_candidate), ("captured readback", captured_after)):
        digest = hashlib.sha256(blob).hexdigest()
        print(f"{label} SHA-256: {digest}")
        if len(blob) != len(source) or digest != ARCHIVED_CANDIDATE_SHA256:
            raise SystemExit(f"FAIL: {label} does not match the archived 16 MiB image")
    if captured_candidate != captured_after or captured_candidate != candidate:
        raise SystemExit("FAIL: captured candidate/readback differ from each other or the reconstruction")
    print("PASS: captured candidate and full-chip readback are identical to the reconstructed 11-byte image")

    length, checksum, whole_sum = apcb_checksum_report(candidate, "reconstructed candidate")

    # Validate that the three nested size fields each grow by exactly four
    # bytes, and that the CBSG group's new end aligns with the increased APCB
    # extent. These are structural checks, not a complete AMD APCB parser.
    parent = 0xAB1434
    parent_len_offset = 0xAB1440
    child_len_offset = 0xAB146C
    old_parent = int.from_bytes(source[parent_len_offset:parent_len_offset + 4], "little")
    new_parent = int.from_bytes(candidate[parent_len_offset:parent_len_offset + 4], "little")
    old_child = int.from_bytes(source[child_len_offset:child_len_offset + 4], "little")
    new_child = int.from_bytes(candidate[child_len_offset:child_len_offset + 4], "little")
    old_apcb_len = int.from_bytes(source[FLASH_APCB + 8:FLASH_APCB + 12], "little")
    print(
        f"CBSG at {parent:#x}: declared length {old_parent:#x}->{new_parent:#x}; "
        f"nested record length {old_child:#x}->{new_child:#x}; "
        f"APCB length {old_apcb_len:#x}->{length:#x}"
    )
    print(
        f"candidate CBSG extent: [{parent:#x}, {parent + new_parent:#x}); "
        f"candidate APCB end: {FLASH_APCB + length:#x}"
    )
    print(
        "bytes in new tail: "
        + candidate[0xAB1478:0xAB1490].hex(" ")
    )
    # ABL's APCB cache builder decodes selector IDs from bits 8..20 and
    # width codes from bits 21..23. In this token-list record, descriptors
    # start at 0xAB1478 and end at selector 0x1fff. Width code zero means
    # one byte; values follow the terminator in descriptor order.
    desc_start = 0xAB1478
    desc_end = 0xAB1488
    descriptors = []
    for offset in range(desc_start, desc_end, 4):
        word = int.from_bytes(candidate[offset:offset + 4], "little")
        selector = (word >> 8) & 0x1FFF
        width_code = (word >> 21) & 0x7
        if selector == 0x1FFF:
            break
        descriptors.append((selector, width_code + 1, word))
    else:
        raise SystemExit("FAIL: no selector-list terminator in reconstructed candidate")
    value_start = offset + 4
    value_bytes = candidate[value_start:value_start + sum(item[1] for item in descriptors)]
    print("decoded type-0x0f descriptors:", [(hex(s), width, hex(w)) for s, width, w in descriptors])
    print(f"candidate packed value bytes at {value_start:#x}: {value_bytes.hex(' ')}")
    if (new_parent - old_parent, new_child - old_child, length - old_apcb_len) != (4, 4, 4):
        raise SystemExit("FAIL: expected all three declared extents to grow by four")
    if descriptors != [(0x20, 1, 0x2001), (0x07, 1, 0x701), (0x16A, 1, 0x16A01)]:
        raise SystemExit("FAIL: candidate token descriptor list differs from expected decode")
    if value_bytes != bytes((0x01, 0xFF, 0x01)):
        raise SystemExit("FAIL: candidate packed token values differ from expected decode")
    if (checksum + sum(candidate[FLASH_APCB:FLASH_APCB + length][:16] +
                        candidate[FLASH_APCB:FLASH_APCB + length][17:]) & 0xFF) != 0:
        raise SystemExit("FAIL: APCB additive checksum does not validate")
    if whole_sum != 0:
        raise SystemExit("FAIL: APCB whole-region sum is not zero")
    print("PASS: reconstructed full image matches the archived candidate/readback hash")
    print("PASS: reconstructed APCB envelope/checksum and +4-byte extents are consistent")
    print("LIMIT: static decode only; no runtime consumption, signature acceptance, POST, or GPU startup was verified")


if __name__ == "__main__":
    main()
