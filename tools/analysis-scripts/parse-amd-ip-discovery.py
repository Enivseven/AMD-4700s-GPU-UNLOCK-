#!/usr/bin/env python3
"""Decode Linux AMD IP-discovery binary v1/v2 tables from a raw discovery blob.

Input may be the discovery binary itself or an extracted PSP $PS1 body whose
first byte is the AMD discovery binary signature. Parsing is bounds checked;
checksums are reported rather than silently trusted.
"""
import argparse
import json
import struct
from pathlib import Path

BIN_SIG = 0x28211407
IPDS_SIG = 0x53445049
HARV_SIG = 0x56524148
TABLE_NAMES = ["IP_DISCOVERY", "GC", "HARVEST_INFO", "VCN_INFO", "MALL_INFO", "NPS_INFO", "MEM_RESERVED_INFO"]
HW_NAMES = {1: "MP1", 2: "MP2", 3: "THM", 4: "SMUIO", 5: "FUSE", 6: "CLKA", 10: "PWR", 11: "GC", 12: "UVD/VCN", 13: "AUDIO_AZ", 14: "ACP", 15: "DCI", 16: "DCO", 17: "XDMA", 18: "DCEAZ", 19: "SDPMUX", 20: "NTB", 24: "IOHC", 28: "L2IMU", 32: "VCE", 34: "MMHUB", 35: "ATHUB", 36: "DBGU_NBIO", 37: "DFX", 38: "DBGU0", 39: "DBGU1", 40: "OSSSYS", 41: "HDP", 42: "SDMA0", 43: "SDMA1", 44: "ISP", 45: "DBGU_IO", 46: "DF", 47: "CLKB", 48: "FCH", 49: "DFX_DAP", 50: "L1IMU_PCIE", 51: "L1IMU_NBIF", 52: "L1IMU_IOAGR", 53: "L1IMU3", 54: "L1IMU4", 55: "L1IMU5", 56: "L1IMU6", 57: "L1IMU7", 58: "L1IMU8", 59: "L1IMU9", 60: "L1IMU10", 61: "L1IMU11", 62: "L1IMU12", 63: "L1IMU13", 64: "L1IMU14", 65: "L1IMU15", 68: "SDMA2", 69: "SDMA3", 70: "PCIE", 80: "PCS", 89: "DDCL", 90: "SST", 91: "LSDMA", 100: "IOAGR", 108: "NBIF", 124: "IOAPIC", 128: "SYSTEMHUB", 144: "NTBCCP", 150: "UMC", 168: "SATA", 170: "USB", 176: "CCXSEC", 200: "XGMI", 216: "XGBE", 255: "MP0", 271: "DMU", 272: "DIO", 274: "DAZ", 294: "ATU", 295: "AIGC"}

def u16(b, o): return struct.unpack_from("<H", b, o)[0]
def u32(b, o): return struct.unpack_from("<I", b, o)[0]
def sum16(b): return sum(b) & 0xffff
def bounds(b, o, n, label):
    if o < 0 or n < 0 or o + n > len(b):
        raise ValueError(f"{label}: range {o:#x}+{n:#x} exceeds input length {len(b):#x}")

def parse(path):
    b = path.read_bytes()
    if len(b) < 12 or u32(b, 0) != BIN_SIG:
        raise ValueError("input does not begin with AMD discovery binary signature 0x28211407")
    major, minor, binary_checksum, binary_size = struct.unpack_from("<HHHH", b, 4)
    table_base = 12 if major < 2 else 16
    if binary_size > len(b):
        raise ValueError(f"declared binary size {binary_size:#x} exceeds input {len(b):#x}")
    # Linux starts the checksum immediately after the binary_checksum field,
    # so binary_size itself and the complete table list are included.
    binary_checksum_actual = sum16(b[10:binary_size])
    if major < 2:
        # Legacy headers used a variable-length list and zero-filled the
        # remaining gap before the first table. Stop at its first null entry.
        table_count = 0
        for i in range(64):
            bounds(b, table_base + i * 8, 8, "legacy table list")
            if b[table_base + i * 8:table_base + (i + 1) * 8] == bytes(8):
                break
            table_count += 1
    else:
        table_count = u16(b, 12)
    bounds(b, table_base, table_count * 8, "table list")
    tables = []
    for i in range(table_count):
        off, checksum, size, pad = struct.unpack_from("<HHHH", b, table_base + i * 8)
        name = TABLE_NAMES[i] if i < len(TABLE_NAMES) else f"table_{i}"
        if off == 0:
            tables.append({"index": i, "name": name, "offset": 0, "size": 0, "checksum_expected": checksum, "checksum_actual": None, "checksum_ok": None})
            continue
        bounds(b, off, size, name)
        actual = sum16(b[off:off + size])
        tables.append({"index": i, "name": name, "offset": off, "size": size, "checksum_expected": checksum, "checksum_actual": actual, "checksum_ok": actual == checksum, "padding": pad})

    out = {"file": str(path), "input_bytes": len(b), "binary": {"signature": f"0x{BIN_SIG:08x}", "version": f"{major}.{minor}", "checksum_expected": binary_checksum, "checksum_actual": binary_checksum_actual, "checksum_ok": binary_checksum_actual == binary_checksum, "size": binary_size, "tables": tables}, "ips": [], "harvest_list": []}
    iptable = next((t for t in tables if t["index"] == 0 and t["offset"]), None)
    if not iptable:
        raise ValueError("IP_DISCOVERY table absent")
    o = iptable["offset"]
    bounds(b, o, 48, "IP discovery header")
    sig, ver, sz, ident, dies = struct.unpack_from("<IHHIH", b, o)
    if sig != IPDS_SIG: raise ValueError(f"IPDS signature mismatch at {o:#x}: {sig:#x}")
    out["ipds_header"] = {"offset": o, "signature": f"0x{sig:08x}", "version": ver, "size": sz, "id": f"0x{ident:08x}", "num_dies": dies}
    if sz > iptable["size"]: raise ValueError("IPDS internal size exceeds table directory size")
    for die_idx in range(dies):
        di = o + 14 + die_idx * 4
        bounds(b, di, 4, "die_info")
        die_id, die_off = struct.unpack_from("<HH", b, di)
        bounds(b, die_off, 4, "die_header")
        got_die, nips = struct.unpack_from("<HH", b, die_off)
        if got_die != die_id: raise ValueError(f"die id mismatch: info={die_id}, header={got_die}")
        pos = die_off + 4
        for idx in range(nips):
            bounds(b, pos, 8, f"IP record {idx}")
            hwid, inst, nbases, maj, min_, rev, flags = struct.unpack_from("<H6B", b, pos)
            rec_len = 8 + nbases * 4
            bounds(b, pos, rec_len, f"IP record {idx} bases")
            bases = list(struct.unpack_from("<" + "I" * nbases, b, pos + 8)) if nbases else []
            out["ips"].append({"die": die_id, "index": idx, "offset": pos, "hw_id": hwid, "name": HW_NAMES.get(hwid, "UNKNOWN"), "instance": inst, "base_count": nbases, "version": f"{maj}.{min_}.{rev}", "harvest": flags & 0xf, "reserved_nibble": flags >> 4, "bases": [f"0x{x:08x}" for x in bases]})
            pos += rec_len
    gc = next((t for t in tables if t["index"] == 1 and t["offset"]), None)
    if gc:
        go = gc["offset"]
        bounds(b, go, 12, "GC info header")
        gc_id, gc_major, gc_minor, gc_size = struct.unpack_from("<IHHI", b, go)
        if gc_id != 0x4347: raise ValueError(f"GC table ID mismatch: {gc_id:#x}")
        if gc_size > gc["size"] or gc_size < 12: raise ValueError("GC table internal size is inconsistent")
        gc_fields_v1 = ["gc_num_se", "gc_num_wgp0_per_sa", "gc_num_wgp1_per_sa", "gc_num_rb_per_se", "gc_num_gl2c", "gc_num_gprs", "gc_num_max_gs_thds", "gc_gs_table_depth", "gc_gsprim_buff_depth", "gc_parameter_cache_depth", "gc_double_offchip_lds_buffer", "gc_wave_size", "gc_max_waves_per_simd", "gc_max_scratch_slots_per_cu", "gc_lds_size", "gc_num_sc_per_se", "gc_num_sa_per_se", "gc_num_packer_per_sc", "gc_num_gl2a", "gc_num_tcp_per_sa", "gc_num_sdp_interface", "gc_num_tcps"]
        gc_fields_v2 = ["gc_num_se", "gc_num_cu_per_sh", "gc_num_sh_per_se", "gc_num_rb_per_se", "gc_num_tccs", "gc_num_gprs", "gc_num_max_gs_thds", "gc_gs_table_depth", "gc_gsprim_buff_depth", "gc_parameter_cache_depth", "gc_double_offchip_lds_buffer", "gc_wave_size", "gc_max_waves_per_simd", "gc_max_scratch_slots_per_cu", "gc_lds_size", "gc_num_sc_per_se", "gc_num_packer_per_sc"]
        fields = gc_fields_v1 if gc_major == 1 else gc_fields_v2 if gc_major == 2 else []
        available = (gc_size - 12) // 4
        values = list(struct.unpack_from("<" + "I" * min(available, len(fields)), b, go + 12)) if fields and available else []
        gc_data = dict(zip(fields, values))
        gc_result = {"offset": go, "version": f"{gc_major}.{gc_minor}", "size": gc_size, "fields": gc_data}
        if gc_major == 1 and all(k in gc_data for k in ("gc_num_se", "gc_num_wgp0_per_sa", "gc_num_wgp1_per_sa", "gc_num_sa_per_se")):
            gc_result["derived_topology_capacity_cus"] = gc_data["gc_num_se"] * gc_data["gc_num_sa_per_se"] * 2 * (gc_data["gc_num_wgp0_per_sa"] + gc_data["gc_num_wgp1_per_sa"])
            gc_result["derived_topology_note"] = "Firmware GC topology fields imply this CU capacity; this is not a live CU count or proof every CU is functional."
        out["gc_info"] = gc_result
    harvest = next((t for t in tables if t["index"] == 2 and t["offset"]), None)
    if harvest:
        ho = harvest["offset"]
        bounds(b, ho, min(harvest["size"], 8), "harvest header")
        hs, hv = struct.unpack_from("<II", b, ho)
        out["harvest_header"] = {"offset": ho, "signature": f"0x{hs:08x}", "version": hv}
        if hs != HARV_SIG: raise ValueError(f"HARV signature mismatch: {hs:#x}")
        for i in range((harvest["size"] - 8) // 4):
            hwid, inst, reserved = struct.unpack_from("<HBB", b, ho + 8 + i * 4)
            if hwid or inst or reserved:
                out["harvest_list"].append({"hw_id": hwid, "name": HW_NAMES.get(hwid, "UNKNOWN"), "instance": inst, "reserved": reserved})
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    result = parse(a.input)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Binary v{result['binary']['version']}, size=0x{result['binary']['size']:x}, checksum={'OK' if result['binary']['checksum_ok'] else 'BAD'}, {len(result['ips'])} IP records")
    for t in result["binary"]["tables"]:
        if t["offset"]:
            print(f"{t['name']:16} off=0x{t['offset']:04x} size=0x{t['size']:04x} checksum={'OK' if t['checksum_ok'] else 'BAD'}")
    for ip in result["ips"]:
        print(f"die{ip['die']}[{ip['index']:02}] {ip['name']:8} hwid={ip['hw_id']:3} inst={ip['instance']} v{ip['version']} harvest={ip['harvest']} bases={','.join(ip['bases'])}")
    if "gc_info" in result:
        print(f"GC table v{result['gc_info']['version']} fields={result['gc_info']['fields']}")
        if "derived_topology_capacity_cus" in result["gc_info"]:
            print(f"GC topology-derived CU capacity: {result['gc_info']['derived_topology_capacity_cus']} (not observed live count)")
    print(f"HARV entries: {result['harvest_list'] or 'empty'}")

if __name__ == "__main__": main()
