#!/usr/bin/env python3
"""Diff EVERY UEFI module (GUID, name, PE32/TE size & SHA-256) between 4700S C03 and BC-250 P5."""
import os, hashlib, re

R = "/home/user/ai-projects/amd-4700s-research/extracted/uefi"
C03 = f"{R}/4700s-c03--C03.fd.dump"
BC5 = f"{R}/bc250-5-00-bin-67dafef3d4bc6622705322--BC250_5.00.bin.fd.dump"

def scan_dump(dump_dir):
    mods = {}  # guid -> {name, size, sha, kind, path}
    for root, dirs, files in os.walk(dump_dir):
        if "info.txt" not in files:
            continue
        if "PE32 image section" not in root and "TE image section" not in root:
            continue
        if "body.bin" not in files:
            continue
        # Parent dir is the FFS file dir (or compressed section -> parent)
        parent = os.path.dirname(root)
        # Walk up until we find an info.txt with File GUID
        cur = parent
        guid, name = None, None
        for _ in range(5):
            it = os.path.join(cur, "info.txt")
            if os.path.isfile(it):
                txt = open(it, errors="ignore").read()
                mg = re.search(r'File GUID:\s*([0-9A-Fa-f-]+)', txt)
                if mg:
                    guid = mg.group(1).upper()
                    # UI name from directory name or UI section
                    bn = os.path.basename(cur)
                    name = re.sub(r'^\d+\s+', '', bn)
                    break
            cur = os.path.dirname(cur)
        if not guid:
            continue
        bp = os.path.join(root, "body.bin")
        b = open(bp, "rb").read()
        h = hashlib.sha256(b).hexdigest()[:16]
        kind = "TE" if "TE image section" in root else "PE32"
        mods[guid] = {"name": name, "size": len(b), "sha": h, "kind": kind, "path": bp}
    return mods

m_c3 = scan_dump(C03)
m_bc = scan_dump(BC5)

print(f"Total executable UEFI modules: C03={len(m_c3)}, BC-250 P5={len(m_bc)}")

only_bc = sorted(set(m_bc) - set(m_c3), key=lambda g: m_bc[g]["name"])
only_c3 = sorted(set(m_c3) - set(m_bc), key=lambda g: m_c3[g]["name"])
both = sorted(set(m_bc) & set(m_c3), key=lambda g: m_c3[g]["name"])

print(f"\n=== MODULES ONLY IN BC-250 P5 ({len(only_bc)}) ===")
for g in only_bc:
    x = m_bc[g]
    print(f"  {x['kind']:4} {x['size']:7}B  {x['name']:38}  {g}")

print(f"\n=== MODULES ONLY IN 4700S C03 ({len(only_c3)}) ===")
for g in only_c3:
    x = m_c3[g]
    print(f"  {x['kind']:4} {x['size']:7}B  {x['name']:38}  {g}")

amd_re = re.compile(r'(Amd|Nbio|Gfx|Smu|Psp|Fabric|Soc|Cpm|Pcie|Mem|Ccx|Apcb|Apob|Fch|Pcd|Vbios|Video|Gop|Cbs)', re.I)
print(f"\n=== AMD / GFX / NBIO / SMU / PSP MODULES IN BOTH WITH DIFFERING HASH ===")
for g in both:
    a, b = m_c3[g], m_bc[g]
    if a["sha"] != b["sha"] and (amd_re.search(a["name"]) or amd_re.search(b["name"])):
        print(f"  {a['kind']:4} C03={a['size']:7}B ({a['sha']})  BC5={b['size']:7}B ({b['sha']})  {a['name']}")
