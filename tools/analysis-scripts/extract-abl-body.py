#!/usr/bin/env python3
"""Strip a compatible $PS1 wrapper; rejects truncated compressed ABL output."""
import argparse, hashlib, json, struct
from pathlib import Path

HEADER = 0x100

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--outdir',required=True,type=Path)
    ap.add_argument('--manifest',required=True,type=Path)
    ap.add_argument('--image',action='append',required=True,metavar='NAME=PATH',help='PSPTool -u output file and output basename')
    a=ap.parse_args(); a.outdir.mkdir(parents=True,exist_ok=True); rows=[]
    for spec in a.image:
        name,sep,path=spec.partition('=')
        if not sep or not name: raise SystemExit('--image must be NAME=PATH')
        src=Path(path); raw=src.read_bytes()
        if len(raw)<HEADER or raw[0x10:0x14]!=b'$PS1': raise SystemExit(f'{src}: missing $PS1 wrapper')
        signed_size=struct.unpack_from('<I',raw,0x14)[0]
        compressed=struct.unpack_from('<I',raw,0x48)[0]
        uncompressed_size=struct.unpack_from('<I',raw,0x50)[0]
        if compressed and uncompressed_size != signed_size:
            raise SystemExit(
                f'{src}: PSPTool --decompress output is bounded by size_signed '
                f'(0x{signed_size:x}), but $PS1 size_uncompressed is '
                f'0x{uncompressed_size:x}; use scripts/extract-full-abl-body.py '
                'on the preserved stored PSP entry'
            )
        end=HEADER+signed_size
        if end!=len(raw): raise SystemExit(f'{src}: expected decompressed wrapper+body size {end}, got {len(raw)}')
        body=raw[HEADER:end]; dest=a.outdir/(name+'.bin'); dest.write_bytes(body)
        rows.append({'label':name,'source':str(src),'source_bytes':len(raw),'source_sha256':sha(raw),'ps1_magic':'$PS1','wrapper_bytes':HEADER,'ps1_compressed_flag':struct.unpack_from('<I',raw,0x48)[0],'ps1_signed_size_field':signed_size,'signature_present_in_psptool_output':False,'body':str(dest),'body_bytes':len(body),'body_sha256':sha(body)})
    a.manifest.parent.mkdir(parents=True,exist_ok=True); a.manifest.write_text(json.dumps(rows,indent=2)+'\n')
    for r in rows: print(json.dumps(r))
if __name__=='__main__': main()
