#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit
fetch() {
  local url=$1 path=$2
  if [ ! -s "$path" ]; then
    curl -fLsS --referer https://www.amd.com/ --max-time 60 "$url" -o "$path.part" || return
    mv "$path.part" "$path"
  fi
  printf '%s\t%s\n' "$path" "$url"
}
fetch https://github.com/LongSoft/UEFITool/releases/download/A76/UEFIExtract_NE_A76_x64_linux.zip tools/UEFIExtract-A76.zip
fetch https://fichiers.touslesdrivers.com/68298/c03.zip originals/4700s-c03.zip
for rev in c06 c07 c08 c09 c0a; do
 fetch "https://drivers.amd.com/drivers/$rev.zip" "originals/4700s-$rev.zip"
done
rg -o '/motherboard/bios/[^" ]+\.zip' sources/retroweb-bc250.html | sort -u | while read -r path; do
 fetch "https://theretroweb.com$path" "originals/${path##*/}"
done
for name in MX25L12872F_AMD_4800S.bin W25Q128JW_AMD_4800S.bin; do
 fetch "https://archive.org/download/w-25-q-128-jw-amd-4800-s/$name" "originals/$name"
done
