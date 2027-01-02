"""Read-only native progress corroboration for the private single-board module.

The caller still validates device identity, real API completion, output and
kernel errors. These samples never signal a fence or permit a submission.
"""
from pathlib import Path
from typing import NamedTuple
import re,time

class Ring(NamedTuple):
    pre:int
    other_vmid:int
    target:int
    processed:int
    written:int
    sampled:int

class State(NamedTuple):
    blocked:int
    other:int
    gfx:Ring
    compute:Ring

def parse(line):
    m=re.fullmatch(r'v=1 blocked=([01]) other=([0-9]+) gfx=([0-9,]+) compute=([0-9,]+)\n?',line)
    if not m or len(line)>256:
        raise ValueError('bad native progress format')
    def ring(v):
        fields=v.split(',')
        if len(fields)!=6 or not all(fields):
            raise ValueError('bad ring fields')
        r=Ring(*map(int,fields))
        if (r.other_vmid>r.pre or r.pre>=2**64 or r.sampled>1 or
                max(r.target,r.processed,r.written)>=2**32):
            raise ValueError('bad ring values')
        return r
    if int(m[2])>=2**64:
        raise ValueError('bad other ring count')
    return State(int(m[1]),int(m[2]),ring(m[3]),ring(m[4]))

class Pending(Exception):
    pass

def check(before,after,gfx,compute):
    if before.blocked or after.blocked or before.other!=after.other:
        raise RuntimeError('quarantine or unexpected ring traffic')
    for name,n in [('gfx',gfx),('compute',compute)]:
        a,b=getattr(before,name),getattr(after,name)
        if type(n)!=int or not 0<=n<2**31:
            raise ValueError('invalid expected count')
        if a.other_vmid!=b.other_vmid or b.pre<a.pre or b.pre-a.pre>n:
            raise RuntimeError(name+' unexpected precommit or VMID')
        if a.pre and not (a.sampled and a.processed==a.target==a.written):
            raise RuntimeError(name+' baseline not settled')
        if b.pre-a.pre!=n:
            raise Pending(name+' precommit missing')
        if not n and a.target!=b.target:
            raise RuntimeError(name+' target changed without precommit')
        if n and a.pre and not (n<=((b.target-a.target)&0xffffffff)<2**31):
            raise RuntimeError(name+' target did not advance')
        if b.pre and not (b.sampled and b.target==b.processed==b.written):
            raise Pending(name+' target and sampled sequences disagree')

def snapshot():
    return parse(Path('/sys/module/amdgpu/parameters/prime_progress317').read_text('ascii'))

def settled(before,gfx,compute,read=snapshot):
    end=time.monotonic()+.100
    while True:
        after=read()
        try:
            check(before,after,gfx,compute)
        except Pending:
            if time.monotonic()>=end:
                raise
            time.sleep(.002)
        else:
            return after
