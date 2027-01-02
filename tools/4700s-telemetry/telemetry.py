"""Read the 4700S fixed sysfs files. No mailbox, target writes, or GPU submission."""
from pathlib import Path
import math, json, argparse, time
ROOT=Path('/sys/module/diode475/parameters')
BASES=(0x59838,0x59874,0x598c8,0x59904)
SENSORS=[base+4*i for base in BASES for i in range(8)]
def words(text,n):
    raw=text.split()
    if len(raw)!=n or any(len(w)!=8 or not all(c in '0123456789abcdefABCDEF' for c in w) for w in raw):
        raise ValueError('bad SMN snapshot')
    out=[int(w,16) for w in raw]
    if 0xffffffff in out: raise ValueError('invalid SMN value')
    return out
def rail(w,scale=None):
    vid=(w>>16)&255
    code=w&255
    valid=bool(w&(1<<24)) and vid<248
    if scale is not None and (not math.isfinite(scale) or scale<=0): raise ValueError('invalid full-scale amps')
    return dict(word=f'{w:08x}',vid=vid,volts=(1550000-6250*vid)/1e6 if valid else None,
                idd_raw=code,code_pct=round(100*code/255,4),
                amps=code*scale/255 if valid and scale is not None else None)
def decode(text,gfx_scale=None,cpu_scale=None):
    g,c,status,cmd,clock=words(text,5)
    v=cmd>>24
    gfx=rail(g,gfx_scale)
    if v>=248:
        gfx.update(volts=None,amps=None)
    return dict(gfx=gfx,cpu=rail(c,cpu_scale),status=f'{status:08x}',
                command_word=f'{cmd:08x}',gfx_cmd_vid=v,gfx_cmd_v=(1550000-6250*v)/1e6 if v<248 else None,
                clock_word=f'{clock:08x}',locked=bool(clock&65536),did=(clock>>20)&127)
def temperatures(text):
    return [((x>>12)&4095)/8-49 for x in words(text,32)]
def sample(gfx_scale=None,cpu_scale=None,include_temps=True):
    result=decode((ROOT/'rails').read_text(),gfx_scale,cpu_scale)
    if include_temps:
        t=temperatures((ROOT/'raw').read_text())
        result.update(diode_c=t,se0_max_c=max(t[:16]),se1_max_c=max(t[16:]),
                      hotspot_c=max(t),mean_c=sum(t)/32)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--samples',type=int,default=1)
    p.add_argument('--interval',type=float,default=.25)
    for name in ['gfx','cpu']:
        p.add_argument('--'+name+'-full-scale-a',type=float,help='Independently calibrated linear full-scale amps for this rail')
    a=p.parse_args()
    if not (1<=a.samples<=100000 and .025<=a.interval<=60):p.error('invalid sample count or interval')
    start=time.monotonic()
    for i in range(a.samples):
        if i:time.sleep(a.interval)
        print(json.dumps(dict(elapsed_s=round(time.monotonic()-start,6),**sample(a.gfx_full_scale_a,a.cpu_full_scale_a))),flush=True)
