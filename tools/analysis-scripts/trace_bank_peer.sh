#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/tools/jdk25/bin:$PATH"
export GHIDRA_JAVA_OPTIONS="-Duser.home=$PWD/tools/ghidra-home -XX:ActiveProcessorCount=2"
for pair in 58.7.1:0x24f70 46.D.0:0x24420; do
ver=${pair%:*}
proj=$(mktemp -d "$PWD/tools/ghidra-projects/entry.XXXXXX")
tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless "$proj" "prox4800" -import "$PWD/extracted/smu/body/SMU_OFFCHIP_FW~0x8_0.$ver.body.bin" -processor Xtensa:LE:32:default -loader-baseAddr 0x0 -noanalysis -deleteProject -scriptPath "$PWD/scripts" -postScript DecodeStartupCases.java "$PWD/logs/xtensa/peer-$ver" "${pair#*:}"
done
