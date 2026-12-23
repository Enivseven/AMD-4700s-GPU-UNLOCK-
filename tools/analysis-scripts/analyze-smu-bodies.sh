#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GHIDRA="$ROOT/tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless"
JAVA_HOME_LOCAL="$ROOT/tools/jdk25"
export PATH="$JAVA_HOME_LOCAL/bin:$PATH"
export GHIDRA_JAVA_OPTIONS="-Duser.home=$ROOT/tools/ghidra-home"
run_one() {
    local project="$1" input="$2" prefix="$3"
    "$GHIDRA" "$ROOT/tools/ghidra-projects" "$project" \
        -import "$ROOT/$input" \
        -processor Xtensa:LE:32:default \
        -loader-baseAddr 0x0 -overwrite -analysisTimeoutPerFile 300 \
        -scriptPath "$ROOT/scripts" \
        -postScript ExportXtensaListing.java "$ROOT/$prefix"
}
run_one smu-c03-body-046d \
    extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.D.0.body.bin \
    logs/xtensa/c03-smu046d-body
run_one smu-c06-body-04610 \
    extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.10.0.body.bin \
    logs/xtensa/c06-smu04610-body
run_one smu-c07-body-04611 \
    extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.11.0.body.bin \
    logs/xtensa/c07-smu04611-body
run_one smu-c0a-body-04612 \
    extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.46.12.0.body.bin \
    logs/xtensa/c0a-smu04612-body
run_one smu-bc250-body-0587 \
    extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.58.7.1.body.bin \
    logs/xtensa/bc250-smu0587-body
