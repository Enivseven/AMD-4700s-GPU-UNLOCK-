#!/usr/bin/env python3
"""Parse Xtensa SMU message queues using the table format described by the BC-250 research repo.

Legacy compatibility format. The field named gate is the PREVIOUS descriptor tail.
Use dispatch_descriptors.py for runtime bounds, raw IDs and actual flags.
Offsets are for header-stripped firmware payloads. The final queue has no following
queue boundary; parsing stops at the first gate word rejected by the source helper's mask.
"""
import argparse, json, struct
from pathlib import Path

GATE_MASK = ~((1 << 0) | (1 << 1) | (1 << 2) | 0x200) & 0xffffffff

def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def is_entry(b, fn):
    if fn < 0 or fn + 4 > len(b): return False
    op = u32(b, fn)
    return (op & 0xff) == 0x36 and (op & 0xff0000) == 0

def parse(path, table, count=8):
    b = path.read_bytes()
    raw_ptrs = [u32(b, table + 4*i) for i in range(count)]
    if any(p >= len(b) for p in raw_ptrs): raise ValueError('queue pointer outside payload')
    # The upstream helper drops repeated pointers before assigning queue IDs.
    ptrs = list(dict.fromkeys(raw_ptrs))
    queues=[]
    for qi, start in enumerate(ptrs):
        entries=[]
        if qi + 1 < len(ptrs):
            end = ptrs[qi+1]
            if end < start: raise ValueError(f'nonmonotonic queue pointers at queue {qi}')
            stops = range(start+4, end+4, 8)
        else:
            stops = range(start+4, len(b)-7, 8)
        for ea in stops:
            if ea+8>len(b): break
            gate, fn = u32(b,ea),u32(b,ea+4)
            if qi == len(ptrs)-1 and not ((gate & GATE_MASK) == 0 and fn < len(b)-4): break
            valid=is_entry(b,fn)
            entries.append({'message_id':len(entries)+1,'entry_offset':ea,'gate':gate,'handler':fn if valid else None,'handler_entry_valid':valid})
        queues.append({'queue_id':qi,'raw_table_slots':[i for i,p in enumerate(raw_ptrs) if p == start], 'queue_start':start,'entries':entries})
    return {'file':str(path),'size':len(b),'table_offset':table,'queue_table_raw':raw_ptrs,'queue_table_deduplicated':ptrs,'queues':queues}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('firmware',type=Path); ap.add_argument('--table',type=lambda x:int(x,0),required=True); ap.add_argument('--count',type=int,default=8); ap.add_argument('--json',type=Path); args=ap.parse_args()
    out=parse(args.firmware,args.table,args.count)
    if args.json: args.json.parent.mkdir(parents=True,exist_ok=True); args.json.write_text(json.dumps(out,indent=2)+'\n')
    for q in out['queues']:
        es=q['entries']; print(f"queue {q['queue_id']} @ {q['queue_start']:#06x}: {len(es)} slots, {sum(e['handler'] is not None for e in es)} handlers")
        for e in es:
            if e['handler'] is not None: print(f"  msg {e['message_id']:#04x} entry {e['entry_offset']:#06x} handler {e['handler']:#07x}")
if __name__=='__main__': main()
