#!/usr/bin/env python3
"""Emit selected queue slots/counts from one or more parse-smu-queues JSON results."""
import argparse, csv, json, sys
from pathlib import Path

Q0_SLOTS=(0x0e,0x18,0x1e)
Q3_SLOTS=(0x43,0x44,0x45,0x4c,0x4e,0x57,0x62)

def handler(q, msg):
    return next((e['handler'] for e in q['entries'] if e['message_id']==msg),None)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--image',action='append',required=True,metavar='LABEL=JSON')
    ap.add_argument('--output',type=Path)
    a=ap.parse_args(); rows=[]
    for item in a.image:
        label,path=item.split('=',1); d=json.loads(Path(path).read_text()); qs=d['queues'];
        row={'label':label,'body':Path(d['file']).name,'table_offset':f"0x{d['table_offset']:x}",
             'raw_queue_pointers':','.join(hex(x) for x in d['queue_table_raw']),
             'logical_queue_pointers':','.join(hex(x) for x in d['queue_table_deduplicated'])}
        for i in (0,3):
            q=qs[i]; row[f'q{i}_slots']=len(q['entries']); row[f'q{i}_handlers']=sum(e['handler'] is not None for e in q['entries'])
        for i in Q0_SLOTS: row[f'q0_{i:02x}']=f"0x{handler(qs[0],i):x}" if handler(qs[0],i) is not None else '-'
        for i in Q3_SLOTS: row[f'q3_{i:02x}']=f"0x{handler(qs[3],i):x}" if handler(qs[3],i) is not None else '-'
        rows.append(row)
    fields=list(rows[0]); out=(a.output.open('w',newline='') if a.output else sys.stdout)
    try:
        w=csv.DictWriter(out,fieldnames=fields,delimiter='\t',lineterminator='\n'); w.writeheader(); w.writerows(rows)
    finally:
        if a.output: out.close()
if __name__=='__main__': main()
