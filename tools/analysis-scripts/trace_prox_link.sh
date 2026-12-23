#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/tools/jdk25/bin:$PATH"
export GHIDRA_JAVA_OPTIONS="-Duser.home=$PWD/tools/ghidra-home -XX:ActiveProcessorCount=2"
proj=$(mktemp -d "$PWD/tools/ghidra-projects/entry.XXXXXX")
mkdir -p extracted/smu/comparison
dd if="$(echo extracted/psp/MX25*/SMU_OFFCHIP_FW*)" of=extracted/smu/comparison/prox4800.body.bin bs=256 skip=1 count=1024 status=none
tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless "$proj" "prox4800" -import "$PWD/extracted/smu/comparison/prox4800.body.bin" -processor Xtensa:LE:32:default -loader-baseAddr 0x0 -noanalysis -deleteProject -scriptPath "$PWD/scripts" -postScript DecodeStartupCases.java "$PWD/logs/xtensa/prox4800-init" 0x26674 0x27e58 0x267d8 0x267e8
