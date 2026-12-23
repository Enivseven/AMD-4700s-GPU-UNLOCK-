#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/tools/jdk25/bin:$PATH"
export GHIDRA_JAVA_OPTIONS="-Duser.home=$PWD/tools/ghidra-home -XX:ActiveProcessorCount=2"
proj=$(mktemp -d "$PWD/tools/ghidra-projects/entry.XXXXXX")
mkdir -p extracted/smu/comparison
tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless "$proj" "prox4800" -import "$PWD/extracted/smu/comparison/prox4800.body.bin" -processor Xtensa:LE:32:default -loader-baseAddr 0x0 -noanalysis -deleteProject -scriptPath "$PWD/scripts" -postScript DecodeStartupCases.java "$PWD/logs/xtensa/prox4800-events" 0x27a08 0x27a18 0x27a28 0x27a38 0x27a48 0x27a88 0x27b40
