#!/usr/bin/env python3
"""Export and validate the offline C03 known-wake-prefix Xtensa artifact."""
from __future__ import annotations
import csv, hashlib, json, re, struct
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'extracted/patch-candidates/c03-rpc-volatile/wake-stage'
BODY = ROOT / 'extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin'
START = 0x12100
ZERO_END = 0x1228a

def sha(data: bytes) -> str: return hashlib.sha256(data).hexdigest()
def main() -> None:
    body = BODY.read_bytes()
    asm = (DIR/'wake_stage.s').read_bytes()
    listing = list(csv.DictReader((DIR/'wake_stage.tsv').open(), delimiter='\t'))
    pc, out = START, bytearray()
    for r in listing:
        a, b = int(r['address'],16), bytes.fromhex(r['bytes'])
        if a != pc: raise SystemExit(f'non-contiguous listing at {a:#x}, expected {pc:#x}')
        out.extend(b); pc += len(b)
    end = pc
    if end > ZERO_END or any(body[START:end]): raise SystemExit('candidate does not fit C03 static zero run')
    if START < 0x120a0 or end > 0x1228a: raise SystemExit('candidate overlaps RPC/scratch or leaves zero run')
    binary = bytes(out)
    decoded = list(csv.DictReader((DIR/'wake_stage.disasm.tsv').open(), delimiter='\t'))
    raw, dpc = bytearray(), START
    for r in decoded:
        a, n, b = int(r['address'],16), int(r['length']), bytes.fromhex(r['bytes'])
        if a != dpc or n != len(b): raise SystemExit(f'independent decode discontinuity at {a:#x}')
        raw.extend(b); dpc += n
    if bytes(raw) != binary: raise SystemExit('raw-binary decode does not reproduce assembled payload')
    flow_targets=[]
    for r in decoded:
        for target in filter(None, r['flows'].split(',')):
            t=int(target,16); flow_targets.append(t)
            if not START <= t < end: raise SystemExit(f'control flow target outside payload: {t:#x}')
    text='\n'.join(r['instruction'] for r in listing)
    for required in ('s32i a4, a3, 0x20c', 's32i a6, a3, 0x204', 's32i a6, a3, 0x208', 's32i a12, a13, 0xe0', 's32i a7, a6, 0x3e4', 's32i a4, a6, 0x3e8'):
        if required not in text: raise SystemExit(f'missing expected operation {required}')
    (DIR/'wake_stage.bin').write_bytes(binary)
    manifest={
      'artifact_kind':'offline Xtensa candidate containing BC handshake and a known post-ack prefix; not full GPU init',
      'target':'AMD 4700S C03 PMFW 0.46.D.0', 'candidate_address':hex(START),
      'source_body':str(BODY.relative_to(ROOT)), 'source_body_sha256':sha(body),
      'source_assembly':'wake_stage.s','source_assembly_sha256':sha(asm),
      'assembler_listing':'wake_stage.tsv','assembler_listing_sha256':sha((DIR/'wake_stage.tsv').read_bytes()),
      'independent_decode':'wake_stage.disasm.tsv','independent_decode_sha256':sha((DIR/'wake_stage.disasm.tsv').read_bytes()),
      'payload':{'address':hex(START),'end_exclusive':hex(end),'length':len(binary),'sha256':sha(binary),'original_static_body_range_zero':True,'independent_decode_matches_all_bytes':True,'all_control_flow_targets_inside_payload':True},
      'behavior':[
        'return 2 without writes if handshake acknowledgement bit 1 was already high',
        'write 0x75767570 to PMFW-local 0x0100b00c; set request bit 0 at local 0x0100b034; poll bit 1 for at most 65536 iterations',
        'on timeout, restore request bit 0 to its prior value and return 0; timing word remains changed',
        'after an observed acknowledgement, write 1 to local 0x0100b004 and 0x0100b008; write 0xf to local 0x0100b2e0',
        'copy the BC-observed 64-bit source value at 0x0115ac1c/0x0115ac20 plus 2 with carry to 0x0113ede4/0x0113ede8',
        'return 3 after this known prefix; it does not mark state 2 or perform BC context/credit restoration'],
      'omissions_and_limits':[
        'does not reproduce pre-handshake command-9, selector-25, six-write preparation, or BC parent-structure-dependent conditional work',
        'omits BC 111-field snapshot/credit restore (63 explicit context fields plus 48 loop-generated values) and its capture function',
        'static zero bytes do not prove writable/executable runtime SRAM or safe calling convention',
        'C03 PMFW-local bus behavior, register semantics, rail/clock preconditions, and hardware response are unverified',
        'loop count is not elapsed time and a single local-bus read can stall',
        'no firmware image was patched; payload was assembled and decoded offline only; do not flash or execute on either board']}
    (DIR/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'validated {len(binary)} bytes {START:#x}..{end:#x}; sha256 {sha(binary)}')
if __name__=='__main__': main()
