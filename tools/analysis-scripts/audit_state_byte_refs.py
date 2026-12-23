#!/usr/bin/env python3
"""Enumerate statically resolved direct accesses to saved SMU state bytes."""
import csv,importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('addrscan',ROOT/'scripts/audit_bc_snapshot_platform_matrix.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
PLATFORMS={
 'BC-P5-0.58.7.1':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin','logs/xtensa/bc250-smu0587-body.instructions.tsv','logs/xtensa/bc250-smu0587-body.functions.tsv',0x12f2e),
 '4700S-C03-0.46.D.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin','logs/xtensa/c03-smu046d-body.instructions.tsv','logs/xtensa/c03-smu046d-body.functions.tsv',0x1228a),
 '4700S-board-stock-0.46.E.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.E.0.body.bin','logs/xtensa/board-smu046e-body.instructions.tsv','logs/xtensa/board-smu046e-body.functions.tsv',0x1229a),
 '4700S-C06-0.46.10.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin','logs/xtensa/c06-smu04610-body.instructions.tsv','logs/xtensa/c06-smu04610-body.functions.tsv',0x122a2),
 '4700S-C07/C08/C09-0.46.11.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin','logs/xtensa/c07-smu04611-body.instructions.tsv','logs/xtensa/c07-smu04611-body.functions.tsv',0x122a2),
 '4700S-C0A-0.46.12.0':('extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin','logs/xtensa/c0a-smu04612-body.instructions.tsv','logs/xtensa/c0a-smu04612-body.functions.tsv',0x122ba),
}
OUT=ROOT/'logs/xtensa/state-byte-reference-matrix.tsv'
def main():
 out=['platform\tstate_byte_address\tinitial_image_value\tfunction\tpc\toperation\tinstruction']
 total=0
 for platform,(body,listing,functions,target) in PLATFORMS.items():
  refs=mod.scan(ROOT/body,ROOT/listing); hits=[r for r in refs if r[2]==target]
  fr=[]
  for line in (ROOT/functions).read_text().splitlines()[1:]:
   a,name,size=line.split('\t');fr.append((int(a,16),name))
  for pc,op,ea,insn in hits:
   func=max((f for f in fr if f[0]<=pc),key=lambda x:x[0])[1]
   value=Path(ROOT/body).read_bytes()[target]
   out.append(f'{platform}\t0x{target:08x}\t0x{value:02x}\t{func}\t0x{pc:05x}\t{op}\t{insn}')
   total+=1
  if not hits: out.append(f'{platform}\t0x{target:08x}\t0x{Path(ROOT/body).read_bytes()[target]:02x}\t-\t-\t-\t(no resolved direct access)')
 OUT.write_text('\n'.join(out)+'\n')
 print(f'Wrote {OUT.relative_to(ROOT)}; direct resolved state-byte accesses: {total}')
 for platform in PLATFORMS:
  n=sum(1 for line in out[1:] if line.startswith(platform+'\t'))
  print(f'{platform}: {n} rows including access rows or one no-access row')
 print('Bound: direct loads/stores through literal bases and simple offsets only; excludes indexed/computed accesses, aliasing, runtime-generated pointers and external processors.')
if __name__=='__main__':main()
