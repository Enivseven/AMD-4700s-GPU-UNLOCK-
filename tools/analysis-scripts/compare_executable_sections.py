#!/usr/bin/env python3
"""Compare extracted UEFI TE/PE32 section bodies by enclosing FFS GUID.

Uses UEFIExtract on temporary image copies. No source firmware is modified.
The report intentionally compares payload hashes, not inferred module behavior.
"""
from __future__ import annotations
import argparse, collections, hashlib, json, shutil, subprocess, tempfile
from pathlib import Path

KINDS = {"TE image section", "PE32 image section"}

def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()

def extract(tool: Path, label: str, image: Path):
    with tempfile.TemporaryDirectory(prefix='uefi-exec-compare-') as td:
        copied=Path(td)/f'{label}.bin'
        shutil.copyfile(image,copied)
        subprocess.run([str(tool),str(copied),'all'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        dump=Path(str(copied)+'.dump')
        rows=[]
        for body in dump.rglob('body.bin'):
            parts=body.relative_to(dump).parts
            kind_index=next((i for i,part in enumerate(parts) if any(k in part for k in KINDS)),None)
            kind=next((k for k in KINDS if kind_index is not None and k in parts[kind_index]),None)
            if not kind: continue
            rows.append({'kind':'TE' if kind.startswith('TE') else 'PE32','sha256':sha256(body),'size':body.stat().st_size,'path':str(Path(*parts[:kind_index]))})
        return {'image':str(image),'image_sha256':sha256(image),'executable_sections':rows}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tool',type=Path,default=Path('tools/uefi/uefiextract'))
    ap.add_argument('images',nargs='+',help='label=path')
    ap.add_argument('--json',type=Path)
    a=ap.parse_args(); tool=a.tool.resolve(); results={}
    for spec in a.images:
        label,sep,path=spec.partition('=')
        if not sep: ap.error(f'expected label=path: {spec}')
        results[label]=extract(tool,label,Path(path).resolve())
    labels=list(results)
    for i,la in enumerate(labels):
      for lb in labels[i+1:]:
        def counts(label):
            c=collections.Counter()
            for r in results[label]['executable_sections']: c[(r['path'],r['kind'],r['sha256'],r['size'])]+=1
            return c
        ca,cb=counts(la),counts(lb)
        added=list((cb-ca).elements()); removed=list((ca-cb).elements())
        print(f'{la} vs {lb}: {len(results[la]["executable_sections"])} vs {len(results[lb]["executable_sections"])} executable sections; same payload records={sum((ca&cb).values())}; removed={len(removed)} added={len(added)}')
        for title,items in [('REMOVED',removed),('ADDED',added)]:
            for path,kind,digest,size in items: print(f'  {title} {Path(path).name} {kind} {size} {digest}')
    if a.json: a.json.write_text(json.dumps(results,indent=2,sort_keys=True)+'\n')
if __name__=='__main__': main()
