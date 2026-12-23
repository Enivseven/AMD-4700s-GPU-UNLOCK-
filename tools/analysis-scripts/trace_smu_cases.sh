#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/tools/jdk25/bin:$PATH"
export GHIDRA_JAVA_OPTIONS="-Duser.home=$PWD/tools/ghidra-home -XX:ActiveProcessorCount=2"
proj=$(mktemp -d "$PWD/tools/ghidra-projects/entry.XXXXXX")
if [ "$#" -eq 0 ]; then set -- 58.7.1 46.D.0; fi
for ver in "${@:-58.7.1}" ; do
tools/ghidra-12.2/ghidra_12.2_PUBLIC/support/analyzeHeadless "$proj" "entry$ver" -import "$PWD"/extracted/smu/body/*0x8_0."$ver".body.bin -processor Xtensa:LE:32:default -loader-baseAddr 0x0 -noanalysis -deleteProject -scriptPath "$PWD/scripts" -postScript DecodeStartupCases.java "$PWD/logs/xtensa/cases-$ver" $(python3 scripts/startup_tables.py "$ver")
done
