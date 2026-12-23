#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p extracted/{packages,images,uefi,psp}
for archive in originals/*.zip sources/amd_smu_reverse_engineering/bc250_bios/*.zip; do
  name=$(basename "$archive" .zip)
  7z t "$archive" > "logs/$name.archive.txt"
  7z x -y "-oextracted/packages/$name" "$archive" >> "logs/$name.archive.txt"
  if [ "$name" = 4700s-c06 ]; then
    7z x -y "-oextracted/packages/$name/nested" "extracted/packages/$name/C06.zip" >> "logs/$name.archive.txt"
  fi
  while IFS= read -r -d '' image; do
    cp -n "$image" "extracted/images/$name--$(basename "$image").fd"
  done < <(find "extracted/packages/$name" -type f -size 16777216c -print0)
done
for image in originals/*4800S.bin sources/bc250-core-cu-unlock/bios/*.ROM sources/AMD-BC-250-UEFI-v2.2-Firmware-Menu-Script/Firmware/*.bin; do
  cp -n "$image" "extracted/images/$(basename "$image").fd"
done
for image in extracted/images/*.fd; do
  name=$(basename "$image" .fd)
  cp -n "$image" "extracted/uefi/$name.fd"
  if [ ! -e "extracted/uefi/$name.fd.report.txt" ]; then
    tools/uefi/uefiextract "extracted/uefi/$name.fd" all > "logs/$name.uefi.txt" 2>&1 || true
  fi
  .venv/bin/psptool "$image" > "logs/$name.psp.txt" 2>&1 || true
  mkdir -p "extracted/psp/$name"
  .venv/bin/psptool -X -n -o "extracted/psp/$name" "$image" > "logs/$name.psp-extract.txt" 2>&1 || true
done
sha256sum originals/* sources/*.tar.gz extracted/images/*.fd > logs/SHA256SUMS
