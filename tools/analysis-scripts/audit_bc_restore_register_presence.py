#!/usr/bin/env python3
"""Cross-reference BC wake restore destination registers against archived SMU code."""
import csv, importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('snapshot_audit',ROOT/'scripts/audit_bc_snapshot_platform_matrix.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
SNAP=ROOT/'logs/xtensa/p5-snapshot.txt'
NAME_MAP=ROOT/'logs/xtensa/p5-snapshot-register-name-map.txt'
CREDIT_TARGETS={0x01109dcc:'GCEA_SDP_BACKDOOR_CMDCREDITS1__POOL_CREDITS_RECEIVED',0x01109dd4:'GCEA_SDP_BACKDOOR_DATACREDITS1__POOL_CREDITS_RECEIVED',0x01109dd8:'GCEA_SDP_BACKDOOR_MISCCREDITS__PRB_RSP_CREDITS_RECEIVED'}
PLATFORMS={
 '4700S-C03-0.46.D.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin','logs/xtensa/c03-smu046d-body.instructions.tsv'),
 '4700S-board-0.46.E.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin','logs/xtensa/board-smu046e-body.instructions.tsv'),
 '4700S-C06-0.46.10.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin','logs/xtensa/c06-smu04610-body.instructions.tsv'),
 '4700S-C07/C08/C09-0.46.11.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin','logs/xtensa/c07-smu04611-body.instructions.tsv'),
 '4700S-C0A-0.46.12.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin','logs/xtensa/c0a-smu04612-body.instructions.tsv'),
}
OUT=ROOT/'logs/xtensa/bc-restore-target-presence-4700s-matrix.tsv'
def main():
 rows=list(csv.DictReader(SNAP.open(),delimiter=' '))
 names={}
 for line in NAME_MAP.read_text().splitlines()[1:]:
  parts=line.split(maxsplit=2)
  if len(parts)>=2: names[int(parts[0],16)]=parts[1]
 targets={int(r['restored_hw'],16):names.get(int(r['restored_hw'],16),'') for r in rows}
 if len(targets)!=63: raise SystemExit(f'expected 63 explicit destinations, got {len(targets)}')
 if any(int(r['saved_hw'],16)!=int(r['restored_hw'],16) for r in rows): raise SystemExit('capture and restore address mismatch in source table')
 for addr,name in CREDIT_TARGETS.items(): targets[addr]=name
 if len(targets)!=66: raise SystemExit(f'expected 66 unique destinations including 3 credit registers, got {len(targets)}')
 out=['platform\ttarget_address\tregister_label\tresolved_loads\tresolved_stores\tpcs_and_instructions']
 total_hits=0
 for platform,(body,listing) in PLATFORMS.items():
  refs=mod.scan(ROOT/body,ROOT/listing)
  for addr,label in sorted(targets.items()):
   hits=[r for r in refs if r[2]==addr]
   loads=[r for r in hits if r[1].startswith('l')]
   stores=[r for r in hits if r[1].startswith('s')]
   total_hits+=len(hits)
   detail=' | '.join(f'{pc:#x} {op} {insn}' for pc,op,_ea,insn in hits)
   out.append(f'{platform}\t0x{addr:08x}\t{label}\t{len(loads)}\t{len(stores)}\t{detail}')
 OUT.write_text('\n'.join(out)+'\n')
 print(f'Compared {len(targets)} unique BC capture/restore destination registers across {len(PLATFORMS)} archived 4700S PMFW bodies.')
 print(f'Simple per-function L32R/MOV/ADDI/ADDMI address scan found {total_hits} exact effective-address references.')
 print(f'TSV: {OUT.relative_to(ROOT)}')
 print('Limit: this negative result does not cover computed/indexed addresses, aliases, helper-dispatched SMN operations, volatile code, or runtime-generated data.')
if __name__=='__main__':main()
