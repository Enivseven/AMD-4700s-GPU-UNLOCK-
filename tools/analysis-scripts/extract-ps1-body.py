#!/usr/bin/env python3
"""Extract the uncompressed, unencrypted signed body from a PSP $PS1 wrapper."""
import argparse, hashlib, json, struct
from pathlib import Path

HEADER = 0x100
SIG_LENGTHS = {0: 0x100, 2: 0x200}

def sha256(b): return hashlib.sha256(b).hexdigest()

def extract(src: Path, outdir: Path):
    raw = src.read_bytes()
    if len(raw) < HEADER or raw[0x10:0x14] != b'$PS1':
        raise ValueError(f'{src}: missing $PS1 at header offset 0x10')
    size_signed = struct.unpack_from('<I', raw, 0x14)[0]
    encrypted = struct.unpack_from('<I', raw, 0x18)[0] == 1
    signed = struct.unpack_from('<I', raw, 0x30)[0]
    sig_type = struct.unpack_from('<I', raw, 0x34)[0]
    compressed = struct.unpack_from('<I', raw, 0x48)[0] == 1
    rom_size = struct.unpack_from('<I', raw, 0x6c)[0]
    if encrypted or compressed:
        raise ValueError(f'{src}: compressed/encrypted bodies need separate handling')
    if signed not in (1, 0xffff0000):
        raise ValueError(f'{src}: unsupported signed flag {signed:#x}')
    sig_len = SIG_LENGTHS.get(sig_type)
    if sig_len is None: raise ValueError(f'{src}: unsupported PSP signature type {sig_type:#x}')
    body_end = HEADER + size_signed
    sig_end = body_end + sig_len
    if sig_end > len(raw) or (rom_size and sig_end > rom_size):
        raise ValueError(f'{src}: body/signature bounds exceed image')
    body, signature = raw[HEADER:body_end], raw[body_end:sig_end]
    outdir.mkdir(parents=True, exist_ok=True)
    dest = outdir / (src.name + '.body.bin')
    dest.write_bytes(body)
    return {
        'source':str(src),'source_bytes':len(raw),'source_sha256':sha256(raw),
        'magic':'$PS1','header_bytes':HEADER,'version_bytes':raw[0x5f:0x63][::-1].hex(),
        'size_signed':size_signed,'compressed':compressed,'encrypted':encrypted,
        'signed_flag':signed,'signature_type':sig_type,'signature_bytes':len(signature),
        'body_bytes':len(body),'body_sha256':sha256(body),'signature_sha256':sha256(signature),
        'rom_size_field':rom_size,'output':str(dest)
    }

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('output_dir',type=Path); ap.add_argument('images',nargs='+',type=Path); ap.add_argument('--manifest',type=Path,required=True); a=ap.parse_args()
    rows=[extract(p,a.output_dir) for p in a.images]
    a.manifest.parent.mkdir(parents=True,exist_ok=True); a.manifest.write_text(json.dumps(rows,indent=2)+'\n')
    for r in rows: print(json.dumps(r))
if __name__=='__main__': main()
