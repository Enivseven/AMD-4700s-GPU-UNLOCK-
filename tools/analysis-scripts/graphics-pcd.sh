#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
for dump in extracted/uefi/*.fd.dump; do
 case "$(basename "$dump")" in
  4700s*) tokens=(0x4b 0x4c);;
  BC250*|bc250*|BIOS-v3.00*|Robin*) tokens=(0x82 0xe6);;
  *) continue;;
 esac
 f=$(find "$dump" -path '* PcdPeim/* Raw section/body.bin' -print -quit)
 if [ -n "$f" ]; then
   printf '%s\n' "$(basename "$dump")"
   python3 scripts/pcd_defaults.py "$f" "${tokens[@]}"
 fi
done
