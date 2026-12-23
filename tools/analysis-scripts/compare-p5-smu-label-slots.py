#!/usr/bin/env python3
"""Compare P5-labeled gfx/gpu/wgp message slots against parsed firmware queue tables.
Labels are retained only as P5-reference annotations, never reassigned to other versions.
"""
import argparse,csv,json,re,sys
from pathlib import Path

def read_reference(path):
    out=[]; q=None
    for line in Path(path).read_text().splitlines():
        m=re.match(r'Start of Queue (\d+)',line)
        if m: q=int(m.group(1)); continue
        m=re.match(r'\s*0x([0-9a-f]+)\s+0x[0-9a-f]+\s+0x[0-9a-f]+\s+(.+)',line,re.I)
        if m and q is not None and re.search(r'gfx|gpu|wgp',m.group(2),re.I): out.append((q,int(m.group(1),16),m.group(2)))
    return out

def load_json(path):
    d=json.loads(Path(path).read_text()); slots=[]
    for q in d['queues']:
        slots.append({e['message_id']:e['handler'] for e in q['entries']})
    return d,slots

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--reference',type=Path,required=True); ap.add_argument('--candidate',action='append',required=True,metavar='LABEL=JSON'); ap.add_argument('--output',type=Path); a=ap.parse_args()
    cands=[]
    for x in a.candidate:
        label,path=x.split('=',1); d,slots=load_json(path); cands.append((label,d,slots))
    fields=['p5_queue','message_id','p5_reference_label']+[x[0] for x in cands]; rows=[]
    for q,i,label in read_reference(a.reference):
        row={'p5_queue':q,'message_id':f'0x{i:02x}','p5_reference_label':label}
        for name,d,slots in cands:
            fn=slots[q].get(i) if q<len(slots) else None
            row[name]=f'0x{fn:x}' if fn is not None else '-'
        rows.append(row)
    f=a.output.open('w',newline='') if a.output else sys.stdout
    try:
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
    finally:
        if a.output:f.close()
if __name__=='__main__':main()
