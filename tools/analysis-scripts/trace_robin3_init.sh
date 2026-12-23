#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/tools/jdk25/bin:$PATH"
export GHIDRA_JAVA_OPTIONS="-Duser.home=$PWD/tools/ghidra-home -XX:ActiveProcessorCount=2"
proj=$(mktemp -d "$PWD/tools/ghidra-projects/entry.XXXXXX")
mkdir -p extracted/smu/comparison
dd if="$(echo extracted/psp/Robin3.*/SMU_OFFCHIP_FW*)" of=extracted/smu/comparison/robin3.body.bin bs=256 skip=1 count=1024 status=none
tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless "$proj" "robin3" -import "$PWD/extracted/smu/comparison/robin3.body.bin" -processor Xtensa:LE:32:default -loader-baseAddr 0x0 -noanalysis -deleteProject -scriptPath "$PWD/scripts" -postScript DecodeStartupCases.java "$PWD/logs/xtensa/robin3-init" 0x1b024 0x234a0 0x242a0 0x23e8c 0x1c300 0x1fa70 0x2a5f8 0x2a618 0x2a628 0x2a638 0x29d04 0x29e44
