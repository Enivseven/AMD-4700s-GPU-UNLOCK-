"""Decode the extra passive counters. No hardware access or workload launch."""
import re
FIELDS=('ready','commit','eop','fallback','signal','signal_error')
EXTRA=r'ring \S+ (?:timeout\b|timed out)|Fence fallback timer expired|unrecovered scheduler timeout|native wait reached|capped wait without ring progress|blocking further native|failed to clear page tables|vm204 rejected|vm205 pending|GPU recovery failed|VM_L2_PROTECTION_FAULT_STATUS: 0x0*[1-9a-f]|amdgpu.*(?:\*ERROR\*|\bBUG:|\bWARNING:)'
def parse(s):
    m=re.fullmatch(r'v=1 gfx=([0-9]+(?:,[0-9]+){5}) compute=([0-9]+(?:,[0-9]+){5})',s)
    if not m or len(s)>300:raise ValueError('bad event record')
    result={}
    for ring,values in zip(('gfx','compute'),m.groups()):
        row=dict(zip(FIELDS,map(int,values.split(','))))
        if row['ready']>15 or any(v>=2**64 for v in row.values()):raise ValueError('counter out of range')
        result[ring]=row
    return result
def validate(s):
    for ring,r in parse(s).items():
        if r['ready']&5!=5:raise ValueError(ring+' missing ready or completion IRQ reference')
        if r['signal_error']:raise ValueError(ring+' signal error')
