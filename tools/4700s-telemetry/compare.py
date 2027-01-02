"""Compare telemetry.py JSON Lines or monitor rows with an idle CSV. No hardware access."""
import argparse,csv,json,math,statistics
from pathlib import Path
DEFAULT=Path(__file__).with_name('idle.csv')
def reference(path=DEFAULT):
    with open(path) as f:
        rows=list(csv.DictReader(f))
    if not rows: raise ValueError('empty baseline')
    out={}
    for k in ('gfx','cpu'):
        codes=[int(x[k+'_idd_raw']) for x in rows]
        products=[float(x[k+'_voltage_v'])*c for x,c in zip(rows,codes)]
        if min(products)<=0 or not all(math.isfinite(x) for x in products): raise ValueError('bad baseline')
        out[k]=(statistics.median(codes),statistics.median(products))
    return out
def compare(row,base):
    out={}
    for k in ('gfx','cpu'):
        rail=row[k]
        vid_v=rail['volts']
        amps=rail.get('amps')
        code=rail['idd_raw']
        out[k]=dict(idd_delta=code-base[k][0],power_ratio=None if vid_v is None else vid_v*code/base[k][1],
                    watts=None if amps is None or vid_v is None else amps*vid_v)
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('--baseline',type=Path,default=DEFAULT)
    args=p.parse_args()
    base=reference(args.baseline)
    data=[]
    with args.trace.open() as stream:
        for line in stream:
            row=json.loads(line)
            data.append(row.get('rails',row))
    if not data:raise ValueError('empty trace')
    for k in base:
        rows=[x for x in data if x[k]['volts'] is not None]
        if not rows:
            print(k,'no active samples')
            continue
        ratios=[compare(x,base)[k] for x in rows]
        print(k,'active/total',len(rows),len(data),'baseline median IDD',base[k][0])
        for name,values in [('idd_raw',[r[k]['idd_raw'] for r in rows]),('volts',[r[k]['volts'] for r in rows])]+[(name,[r[name] for r in ratios]) for name in ('idd_delta','power_ratio','watts')]:
            if None in values:print(name,'unavailable')
            else:print(name,'min/median/max',*[round(x,5) for x in (min(values),statistics.median(values),max(values))])
