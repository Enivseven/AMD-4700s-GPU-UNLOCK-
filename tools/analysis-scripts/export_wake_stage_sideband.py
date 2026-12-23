#!/usr/bin/env python3
"""Validate/export the offline C03 BC-prefix variant with native sideband clear."""
from __future__ import annotations
import csv, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear'
BODY=ROOT/'extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin'
START=0x12100
ZERO_END=0x1228a

def sha(b:bytes)->str:return hashlib.sha256(b).hexdigest()
def rows(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def main():
    body=BODY.read_bytes(); asm=(DIR/'wake_stage_sideband.s').read_bytes()
    ar=rows(DIR/'wake_stage_sideband.tsv'); pc=START; code=bytearray()
    for r in ar:
        a=int(r['address'],16); b=bytes.fromhex(r['bytes'])
        if a!=pc:raise SystemExit(f'assembler gap at {a:#x}, expected {pc:#x}')
        code.extend(b);pc+=len(b)
    end=pc; binary=bytes(code)
    if end>ZERO_END or any(body[START:end]):raise SystemExit('payload does not fit original C03 static zero run')
    if START<0x120a0:raise SystemExit('payload overlaps RPC/scratch area')
    dr=rows(DIR/'wake_stage_sideband.disasm.tsv'); dpc=START; decoded=bytearray(); calls=[]; internal=[]
    for r in dr:
        a=int(r['address'],16); n=int(r['length']); b=bytes.fromhex(r['bytes'])
        if a!=dpc or len(b)!=n:raise SystemExit(f'raw decode discontinuity at {a:#x}')
        decoded.extend(b);dpc+=n
        for target in filter(None,r['flows'].split(',')):
            t=int(target,16)
            if START<=t<end:internal.append(t)
            else:calls.append((a,t,r['instruction']))
    if decoded!=binary or dpc!=end:raise SystemExit('independent raw decode does not reproduce all bytes')
    if calls!=[(0x121b2,0x1edf0,'call8 0x0001edf0')]:raise SystemExit(f'unexpected external flow(s): {calls}')
    it='\n'.join(r['instruction'] for r in ar)
    for need in ('call8 0x1edf0','s32i a12, a13, 0xe0','s32i a7, a6, 0x3e4','s32i a4, a6, 0x3e8'):
        if need not in it:raise SystemExit(f'missing expected operation {need}')
    # Windowed call8 rotates caller a10/a11 into callee a2/a3. Verify that
    # the candidate really supplies the intended helper arguments (1, 0).
    call_index=next((i for i,r in enumerate(ar) if 'call8 0x1edf0' in r['instruction']),None)
    if call_index is None or call_index < 2:
        raise SystemExit('missing candidate call8 setup for C03 helper')
    call_args=[ar[call_index-2]['instruction'].replace(' ',''),ar[call_index-1]['instruction'].replace(' ','')]
    if call_args != ['movia10,1','movia11,0']:
        raise SystemExit(f'C03 helper call8 must pass caller a10/a11 = (1,0); got {call_args}')
    # Verify the linked target lies in the C03 body and is the known bit-1 RMW helper.
    helper='\n'.join(r['mnemonic_and_operands'] for r in rows(ROOT/'logs/xtensa/c03-smu046d-body.instructions.tsv') if 0x1edf0<=int(r['address'],16)<=0x1ee25)
    for need in ('ssl a2','sll a2, a4','or a8, a8, a2','and a9, a9, a10','s32i a9, a5, 0x1f0'):
        if need not in helper:raise SystemExit(f'C03 helper audit missing {need}')
    (DIR/'wake_stage_sideband.bin').write_bytes(binary)
    manifest={
      'artifact_kind':'offline Xtensa candidate: fragment of a conditional BC state transition plus call to the existing C03 sideband RMW helper; not a cold-start GPU initializer',
      'state_machine_qualification':'BC source transition returns when its state byte is 2; saved BC and board-stock 046E initial state bytes are 2. Candidate bypasses the state guard and has no captured runtime context.',
      'target':'AMD 4700S C03 PMFW 0.46.D.0','candidate_address':hex(START),
      'source_body':str(BODY.relative_to(ROOT)),'source_body_sha256':sha(body),
      'source_assembly':'wake_stage_sideband.s','source_assembly_sha256':sha(asm),
      'assembler_listing':'wake_stage_sideband.tsv','assembler_listing_sha256':sha((DIR/'wake_stage_sideband.tsv').read_bytes()),
      'raw_import_input':'wake_stage_sideband.raw.bin','raw_import_input_sha256':sha((DIR/'wake_stage_sideband.raw.bin').read_bytes()),
      'independent_decode':'wake_stage_sideband.disasm.tsv','independent_decode_sha256':sha((DIR/'wake_stage_sideband.disasm.tsv').read_bytes()),
      'payload':{'address':hex(START),'end_exclusive':hex(end),'length':len(binary),'sha256':sha(binary),'original_static_body_range_zero':True,'independent_decode_matches_all_bytes':True,'internal_control_flow_targets_inside_payload':True,'only_external_control_flow_is_call_to_native_c03_helper_0x1edf0':True},
      'behavior':['return 2 without writes if handshake acknowledgement bit 1 was already high','write 0x75767570 to local 0x0100b00c, set bit 0 at local 0x0100b034, then poll bit 1 for at most 65536 iterations','on timeout restore request bit 0 to its prior state and return 0; timing word remains changed','after observed acknowledgement write 1 to local 0x0100b004 and 0x0100b008 and 0xf to local 0x0100b2e0','call C03 native helper 0x1edf0 with (1,0): candidate places args in caller a10/a11, which call8 presents as callee a2/a3; helper clears bit 1 of local word 0x0115abf0','copy the observed BC 64-bit source at 0x0115ac1c/20 plus 2 with carry to 0x0113ede4/e8; return 3'],
      'omissions_and_limits':['omits BC pre-handshake command-9, selector-25, six-write prep and parent-dependent conditional work','omits BC 111-field snapshot/credit restore and capture path; does not mark startup state 2','C03 prep already calls helper 0x1edf0 with (1,1) and sets bit 1; runtime meaning of the word and whether clearing it is correct at this point are unknown','C03 local bus/register behavior, rails/clocks, executable SRAM permissions, invocation ABI and hardware response remain unverified','the poll count is not elapsed time and a single bus read could stall','no firmware image was changed and the binary has not been run; do not flash or execute on either board']}
    (DIR/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (DIR/'README.md').write_text(f'''# C03 conditional state-transition fragment with sideband clear (offline artifact)\n\nThis alternate {len(binary)}-byte Xtensa artifact is assembled at candidate body address `0x{START:05x}`. It adds one observed BC post-handshake action to the earlier prefix: a call to C03's existing helper `0x1edf0` with `(1,0)`, clearing bit 1 in the word derived as `0x0115aa00 + 0x1f0 = 0x0115abf0`.\n\nC03's main prep path already calls the same helper with `(1,1)`, setting bit 1. This establishes that C03 uses the same helper and address in firmware. It does **not** establish that the bit is a graphics-wake phase flag or that the BC clear belongs in the C03 path; the meaning remains unknown. The candidate invokes the existing helper rather than copying its operation.\n\nThe other operations are the handshake and known BC parent prefix: request value `0x75767570` at `0x0100b00c`, request/ack word `0x0100b034`, post-ack writes at `0x0100b004`, `0x0100b008`, and `0x0100b2e0`, followed by the 64-bit `+2` transfer to the RLC timestamp destination. Timeout is bounded by an instruction count and restores request bit 0, but not the timing word.\n\nThe copied BC source sits inside a conditional state-1-to-state-2 transition, not an established cold-start initializer: the source returns immediately if the state byte is already 2, and the saved BC and 046E images initialize that byte to 2. This candidate bypasses that guard. It lacks the paired state-3 context capture and is not a demonstrated cold-start GPU path. See `logs/xtensa/bc-state-transition-vs-cold-start-2026-12-14.md`.

This is not a full GPU initializer. It omits the pre-handshake work and the 111-field context/credit restoration plus capture path, and it does not mark state 2. A successful return would not prove GPU command processing, CUs, GDDR6 access, Vulkan, or LLM inference. Static placement in the C03 zero run does not prove runtime SRAM mapping, write/execute permission, ABI correctness, safe register semantics, or a hardware response.\n\nIndependent raw-binary Ghidra decode from the retained `wake_stage_sideband.raw.bin` import matches every byte. The only external branch target is the verified C03 helper at `0x1edf0`; internal control flow remains inside the candidate.\n\n**Offline only. Do not flash or execute this artifact.** No board or firmware was modified.\n\n- Binary SHA-256: `{sha(binary)}`\n- Source: `wake_stage_sideband.s`\n- Build listing: `wake_stage_sideband.tsv`\n- Raw Ghidra import input: `wake_stage_sideband.raw.bin`\n- Independent decode: `wake_stage_sideband.disasm.tsv`\n- Manifest: `manifest.json`\n- Rebuild/validate: `python3 scripts/export_wake_stage_sideband.py` after refreshing the Ghidra assembly and raw-decode listings\n''')
    print(f'validated {len(binary)} bytes {START:#x}..{end:#x}; sha256 {sha(binary)}')
if __name__=='__main__':main()
