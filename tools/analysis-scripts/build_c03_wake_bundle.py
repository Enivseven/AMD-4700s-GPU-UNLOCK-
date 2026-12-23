#!/usr/bin/env python3
"""Package C03 volatile RPC hook/stub and offline wake payload as Intel HEX.

This produces a data bundle only. It never writes hardware or firmware.
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'extracted/patch-candidates/c03-rpc-volatile'
STAGE=BASE/'wake-stage-sideband-clear'
BODY=ROOT/'extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin'
OUT=BASE/'wake-stage-sideband-clear-bundle'
SEGMENT_BASE=0x10000

def sha(b:bytes)->str:return hashlib.sha256(b).hexdigest()
def record(addr:int,typ:int,data:bytes)->str:
    body=bytes((len(data),(addr>>8)&255,addr&255,typ))+data
    return ':'+(body+bytes(((-sum(body))&255,))).hex().upper()
def parse_hex(text:str):
    base=0;segments=[]
    for line in text.splitlines():
        if not line.startswith(':'):continue
        raw=bytes.fromhex(line[1:]); n=raw[0]; addr=int.from_bytes(raw[1:3],'big'); typ=raw[3]; data=raw[4:4+n]
        if len(raw)!=n+5 or sum(raw)&255:raise ValueError('bad Intel HEX record/checksum')
        if typ==2:base=int.from_bytes(data,'big')<<4
        elif typ==0:segments.append((base+addr,data))
        elif typ==1:break
        else:raise ValueError(f'unsupported record type {typ}')
    return segments

def coalesce(segments):
    out=[]
    for addr,data in segments:
        if out and out[-1][0]+len(out[-1][1])==addr:
            old_addr,old_data=out[-1];out[-1]=(old_addr,old_data+data)
        else:out.append((addr,data))
    return out

def main():
    body=BODY.read_bytes(); hook=(BASE/'hook.bin').read_bytes(); stub=(BASE/'rpc_stub.bin').read_bytes(); payload=(STAGE/'wake_stage_sideband.bin').read_bytes()
    if len(hook)!=3 or len(stub)!=72:raise SystemExit('unexpected C03 hook/stub length')
    if body[0x1ba62:0x1ba65]!=bytes.fromhex('ad02b2'):raise SystemExit('C03 hook original bytes changed')
    for start,data in ((0x12000,stub),(0x12100,payload)):
        if any(body[start:start+len(data)]):raise SystemExit(f'code range {start:#x} is not zero-filled C03 body space')
    sources=[(0x12000,stub),(0x12100,payload),(0x1ba62,hook)]
    if any(a<SEGMENT_BASE or a+len(b)>SEGMENT_BASE+0x10000 for a,b in sources):raise SystemExit('segment outside selected Intel HEX segment window')
    lines=[record(0,2,(SEGMENT_BASE>>4).to_bytes(2,'big'))]
    for address,data in sources:
        offset=address-SEGMENT_BASE
        for i in range(0,len(data),16):lines.append(record(offset+i,0,data[i:i+16]))
    lines.append(record(0,1,b'')); text='\n'.join(lines)+'\n'
    parsed=parse_hex(text)
    if coalesce(parsed)!=sources:raise SystemExit('round-trip Intel HEX parse differs from input segments')
    OUT.mkdir(parents=True,exist_ok=True)
    hexpath=OUT/'c03_wake_runtime_segments.hex';hexpath.write_text(text)
    manifest={
      'artifact_kind':'offline Intel HEX data bundle for a partial conditional state-transition fragment; not a firmware image or complete GPU initializer',
      'state_machine_qualification':'BC source returns when state byte is 2; initial BC and 046E saved bytes are 2. This bundle bypasses the state guard and lacks captured context; not a demonstrated cold-start path.',
      'target':'AMD 4700S C03 PMFW 0.46.D.0','source_body':str(BODY.relative_to(ROOT)),'source_body_sha256':sha(body),
      'intel_hex_file':str(hexpath.relative_to(ROOT)),'intel_hex_sha256':sha(text.encode()),
      'address_encoding':{'record_type':2,'segment_base':hex(SEGMENT_BASE),'semantics':'addresses are SMU-local PMFW body offsets, matching the public patcher\'s Intel HEX parser'},
      'segments':[{'address':hex(a),'length':len(d),'sha256':sha(d),'role':role} for (a,d),role in zip(sources,['C03-specific call-any-function RPC stub','offline BC handshake/post-ack payload with C03 sideband-helper call','C03-specific hook jump from 0x1ba62 to 0x12000'])],
      'invocation_contract':{'RPC_scratch':'existing call-any-function stub uses 0x12080: fn dword, five args, result at +0x18','payload_function':'0x12100','suggested_argument_count':0,'return_values':{'0':'ack timed out (request bit restored; timing word changed)','2':'ack bit already high; no writes','3':'known partial post-ack prefix completed'}},
      'not_included':['C03 port of the ring/transfer-table corruption and Q3 permission unlock','a C03-capable SRAM write/verification loader','dynamic scratch-block invocation or result polling','BC pre-handshake work and the 111-field snapshot/credit capture/restore','hardware recovery, watchdog, reset or rollback mechanism'],
      'safety_and_limits':['Data bundle only; generator writes files, never hardware or firmware','Do not pass this bundle to the BC-250 patcher: the C03 memory-write/unlock path is unverified','No signed PSP/SMU image was modified; this cannot be flashed as BIOS','Execution would issue unvalidated PMFW-local register accesses; no hardware execution is authorized by this artifact','Static zero-filled placement does not prove runtime SRAM mapping, permissions, safe timing, or GPU response']}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (OUT/'README.md').write_text(f'''# C03 conditional state-transition fragment bundle (offline only)\n\n`c03_wake_runtime_segments.hex` packages three data segments for the archived C03 PMFW: the C03-specific RPC stub at `0x12000`, the 265-byte partial state-transition payload at `0x12100`, and the C03-specific hook jump at `0x1ba62`. The generator validates the original body hash inputs, zero-filled code ranges, expected original hook bytes, record checksums, and round-trip addresses. Intel HEX uses type-2 segment base `0x10000`, as the public BC patcher's parser expects.\n\nThe payload's intended call target is `0x12100`; with the RPC stub installed and a compatible C03 call interface, the scratch block contract would permit a call with zero arguments. That is a static integration description only. The public BC patcher's unlock and write path is BC-specific and has not been ported or validated on C03. Do not feed this file to that patcher or run an invocation.\n\nThis is not a BIOS image, not an SPI image, and not a complete unlock tool. The state-transition fragment excludes pre-handshake work and the BC context/credit snapshot restore, and makes unvalidated writes. The BC source returns early when its state is 2; saved BC and board-stock 046E state bytes both initialize to 2. This fragment bypasses that guard and is not a demonstrated cold-start GPU initializer. See `logs/xtensa/bc-state-transition-vs-cold-start-2026-12-14.md`. No hardware was touched.\n\nBundle SHA-256: `{sha(text.encode())}`. See `manifest.json` and source candidate `../wake-stage-sideband-clear/`.\n''')
    print(f'wrote {hexpath.relative_to(ROOT)} with {len(parsed)} data records; sha256 {sha(text.encode())}')
if __name__=='__main__':main()
