#!/usr/bin/env python3
"""Build a board-stock 0.46.E offline-only C03-style partial wake bundle."""
from pathlib import Path
import csv, hashlib, json
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'extracted/patch-candidates/board-stock-046e-rpc-volatile'
OUT=BASE/'wake-stage-sideband-clear-bundle'
STOCK=ROOT/'extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin'
ASM=OUT/'wake_stage_sideband.s'
TSV=OUT/'wake_stage_sideband.tsv'
DECODE=OUT/'wake_stage_sideband.disasm.tsv'
BODY=STOCK.read_bytes()
START=0x12100
ZERO_END=0x1228a

def sha(b): return hashlib.sha256(b).hexdigest()
def ihex(addr, typ, data):
    row=bytes((len(data),(addr>>8)&255,addr&255,typ))+data
    return ':'+(row+bytes(((-sum(row))&255,))).hex().upper()
def main():
    if len(BODY)!=0x40000: raise SystemExit('unexpected 0.46.E PMFW body size')
    if BODY[0x1ba62:0x1ba65]!=bytes.fromhex('ad02b2'): raise SystemExit('stock hook-site bytes differ')
    if any(BODY[0x12000:0x12048]): raise SystemExit('RPC stub candidate region is not zero-filled')
    if ASM.read_text().count('call8 0x1ee10')!=1: raise SystemExit('expected exactly one native sideband-helper call to 0x1ee10')
    rows=list(csv.DictReader(TSV.open(),delimiter='\t'))
    pc=START; code=bytearray()
    for r in rows:
        a=int(r['address'],16); data=bytes.fromhex(r['bytes'])
        if a!=pc: raise SystemExit(f'assembler TSV discontinuity at {a:#x}, expected {pc:#x}')
        code.extend(data); pc+=len(data)
    payload=bytes(code); end=pc
    dec=list(csv.DictReader(DECODE.open(),delimiter='\t'))
    decoded=bytearray(); dpc=START; external=[]
    for r in dec:
        a=int(r['address'],16); n=int(r['length']); data=bytes.fromhex(r['bytes'])
        if a!=dpc or len(data)!=n: raise SystemExit(f'Ghidra decode discontinuity at {a:#x}')
        decoded.extend(data); dpc+=n
        for target in filter(None,r['flows'].split(',')):
            t=int(target,16)
            if not START<=t<end: external.append((a,t))
    if bytes(decoded)!=payload or dpc!=end: raise SystemExit('independent Ghidra decode differs from assembled candidate')
    if external!=[(0x121b2,0x1ee10)]: raise SystemExit(f'unexpected external flow targets: {external}')
    if not payload or end>ZERO_END or any(BODY[START:end]): raise SystemExit('payload does not fit original zero-filled region')
    if len(payload)!=265: raise SystemExit(f'unexpected payload length {len(payload)}')
    # The source candidate is the same sequence as C03, with its one native-helper call retargeted.
    c03=ROOT/'extracted/patch-candidates/c03-rpc-volatile/wake-stage-sideband-clear/wake_stage_sideband.bin'
    prior=c03.read_bytes()
    if len(prior)!=len(payload): raise SystemExit('C03 comparison candidate has unexpected length')
    diffs=[i for i,(a,b) in enumerate(zip(prior,payload)) if a!=b]
    if len(diffs)!=1 or diffs[0] not in range(179,182): raise SystemExit(f'expected a one-byte displacement change in the helper call instruction; found differing byte positions {diffs}')
    hook=(BASE/'hook.bin')
    stub=(BASE/'rpc_stub.bin')
    # Reuse the already independently validated hook/stub because the stock handler bytes and epilogue match C03.
    source_base=ROOT/'extracted/patch-candidates/c03-rpc-volatile'
    hook_bytes=(source_base/'hook.bin').read_bytes(); stub_bytes=(source_base/'rpc_stub.bin').read_bytes()
    if len(hook_bytes)!=3 or len(stub_bytes)!=72: raise SystemExit('unexpected hook/stub size')
    # Existing stock SMU bytes at the hook site and handler/return instruction sequence match the C03 target.
    ref=ROOT/'logs/xtensa/board-smu046e-body.instructions.tsv'
    ins=list(csv.DictReader(ref.open(),delimiter='\t'))
    by={int(r['address'],16):r['mnemonic_and_operands'] for r in ins}
    expected={0x1ba50:'entry a1, 0x20',0x1ba53:'mov.n a10, a2',0x1ba55:'call8 0x00000ffc',0x1ba62:'mov.n a10, a2',0x1ba64:'movi a11, 0xff',0x1ba67:'call8 0x00000fa8',0x1ba6a:'retw.n'}
    if any(by.get(a)!=v for a,v in expected.items()): raise SystemExit('board-stock RPC hook context differs from expected C03-compatible sequence')
    segments=[(0x12000,stub_bytes),(START,payload),(0x1ba62,hook_bytes)]
    lines=[ihex(0,2,(0x10000>>4).to_bytes(2,'big'))]
    for address,data in segments:
        off=address-0x10000
        for i in range(0,len(data),16): lines.append(ihex(off+i,0,data[i:i+16]))
    lines.append(ihex(0,1,b'')); text='\n'.join(lines)+'\n'
    (OUT/'wake_runtime_segments.hex').write_text(text)
    (OUT/'wake_stage_sideband.raw.bin').write_bytes(payload)
    manifest={
      'artifact_kind':'offline Intel HEX data bundle; partial conditional state-transition fragment only; not a firmware image or complete GPU initializer',
      'state_machine_qualification':'BC source returns when state byte is 2; initial BC and 046E saved bytes are 2. This fragment bypasses the state guard and lacks context captured on the paired state-3 path; not a demonstrated cold-start path.',
      'target':'physical board-stock AMD 4700S PMFW 0.46.E.0 (body extracted from recovery-dec06/board-stock.bin)',
      'board_stock_pmf_body_sha256':sha(BODY),'board_stock_spi_sha256':sha((ROOT/'recovery-dec06/board-stock.bin').read_bytes()),
      'payload':{'address':hex(START),'length':len(payload),'sha256':sha(payload),'helper_target':'0x1ee10 (board-stock native helper; C03 equivalent is 0x1edf0)','stock_zero_range_proven':True,'independent_Ghidra_decode_matches_all_bytes':True,'only_external_control_flow':{'from':'0x121b2','to':'0x1ee10'},'diff_vs_C03_candidate_byte_positions':diffs},
      'build_sources':{'assembly':'wake_stage_sideband.s','assembly_sha256':sha(ASM.read_bytes()),'assembler_listing':'wake_stage_sideband.tsv','assembler_listing_sha256':sha(TSV.read_bytes()),'independent_Ghidra_decode':'wake_stage_sideband.disasm.tsv','independent_Ghidra_decode_sha256':sha(DECODE.read_bytes())},
      'hook':{'address':'0x1ba62','original_bytes':BODY[0x1ba62:0x1ba65].hex(),'replacement_bytes':hook_bytes.hex(),'stock_handler_context_matches_C03':True},
      'rpc_stub':{'address':'0x12000','length':len(stub_bytes),'sha256':sha(stub_bytes),'reused_from':'C03 candidate; board-stock handler/epilogue instruction sequence matched statically'},
      'bundle':{'file':'wake_runtime_segments.hex','sha256':sha(text.encode()),'segments':[{'address':hex(a),'length':len(d),'sha256':sha(d)} for a,d in segments]},
      'not_included':['C03/board-specific unlock and SRAM write path','verified runtime loader or invocation','BC pre-handshake work','the paired 111-field snapshot/credit capture and restore','state-2 transition','timeout timing-register restore and hardware recovery'],
      'limits':['The payload sends unvalidated PMFW-local register accesses and has not run on hardware','stock zero bytes do not prove writable/executable runtime SRAM','static handler similarity does not prove the C03 RPC path works on this stock board','no complete GPU initialization, CU exposure, driver initialization, Vulkan or inference result is established','offline candidate only; do not flash or execute']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (OUT/'README.md').write_text(f'''# Board-stock 0.46.E conditional state-transition fragment (offline only)\n\nThis bundle targets the PMFW body extracted from the preserved physical-board image `recovery-dec06/board-stock.bin` (SPI SHA-256 `{manifest['board_stock_spi_sha256']}`). The target body is version 0.46.E.0. Compared with the C03 candidate, the payload changes only the 3-byte `call8` target for the board's corresponding native helper (`0x1ee10`, vs C03 `0x1edf0`); the board's original hook bytes and handler/return sequence match the C03 hook context.\n\nGhidra 12.2 independently decoded all 265 payload bytes and confirmed its sole external call target is the board helper at `0x1ee10`. The Intel HEX contains the 72-byte RPC stub at `0x12000`, 265-byte partial sequence at `0x12100`, and hook jump at `0x1ba62`. This is a fragment of a conditional state transition, not a cold-start initializer. It is a data artifact, **not** a BIOS or SPI image. The sequence omits BC pre-handshake work, snapshot/credit capture and restore, and state 2; no board-specific loader/invocation or recovery path is verified. It is not a complete GPU unlocker.\n\n**State-machine qualification:** the source BC routine returns immediately if its state byte is already 2; both saved BC P5 and board-stock 046E images initialize that byte to 2. The larger BC sequence runs only on a conditional state transition and consumes context captured on a separate state-3 path. This bundle bypasses the guard and lacks that captured context, so it is not evidence of a cold-start GPU enable path. See `logs/xtensa/bc-state-transition-vs-cold-start-2026-12-14.md`.

**Do not flash or execute.** No board or firmware was modified. Bundle SHA-256: `{sha(text.encode())}`. Assembly source and listing are retained alongside this README.\n''')
    print(f'wrote {OUT.relative_to(ROOT)}/wake_runtime_segments.hex; body={manifest["board_stock_pmf_body_sha256"]}; payload={sha(payload)}; bundle={sha(text.encode())}')
if __name__=='__main__': main()
