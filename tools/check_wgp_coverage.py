"""Offline audit of 4700S vector-add captures. Python 3.10+, no device access."""
import argparse
from pathlib import Path
import re

CODES = (0, 1, 2, 8, 9, 16, 17, 18, 24, 25)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(text, target):
    """Return one pair of raw hardware masks per dispatch."""
    def rows(tag):
        return [dict(re.findall(r'(\w+)=(\S+)', line.split(tag, 1)[1]))
                for line in text.splitlines() if tag in line]

    check(not re.search(r'hardware fence pending|partial124|rc=-|kernel BUG|Oops:|page fault', text),
          'kernel or submission failure')
    begin, = rows('bound122 begin ')
    end, = rows('bound122 end ')
    check(int(begin['target']) == target == int(end['target']) and end['rc'] == '0',
          'wrong target or incomplete job')
    seq = int(begin['seq'])
    ramp = target in (304, 308, 312, 316, 320)
    check(ramp or 1 <= target <= 40, 'unsupported target')
    # Preserve the trial index in each record.
    schedule = [r for r in rows('sched119 ') if 'trial' in r]
    results = [r for r in rows('shader119 ') if 'valid' in r]
    places = rows('raw132 ')
    selects = rows('ramp132 ' if ramp else 'select133 ')
    check(all(len(x) == 4 for x in (schedule, results, places, selects)), 'missing or duplicate record')
    output = []
    sizes = (4, 8, 16, 32) if ramp else (16, 64, 256, 1024)
    for i, groups in enumerate(sizes, 1):
        f, v, p, sel = (x[i-1] for x in (schedule, results, places, selects))
        check(all(int(x['trial']) == i for x in (f, v, p)), 'trial order')
        check(int(sel['target']) == target == int(p['target']), 'target mismatch')
        check(int(f['start']) == seq and f['status'] == '1' and f['verified'] == '1'
              and int(f['mapping']) == seq + 1 and 0 < int(f['vmid']) < 8, 'mapping fence')
        seq += 2
        check(seq == int(f['emitted']) == int(f['completed']) == int(v['seq']), 'completion fence')
        n = groups * 32
        check(v['valid'] == f'{n}/{n}' and all(int(v[k]) == 0 for k in
              ('wrong', 'missing', 'outside', 'inconsistent', 'guard_changes', 'check')), 'lane checks')
        for j, field in ((0, 'first'), (n-1, 'last')):
            expected = ((0x9e3779b9 * (j+1)) ^ i) + 0x7f4a7c15 * (j ^ 0x1357) + i - 1
            check(int(v[field], 0) == expected & 0xffffffff, 'vector endpoint')
        masks = tuple(int(p[k], 0) for k in ('se0', 'se1'))
        if ramp:
            width = (target-300)//4
            bits = sum(0x401 << (2*j) for j in range(width))
            allowed = sum(1 << c for c in CODES[:width] + CODES[5:5+width])
            check(int(sel['groups']) == groups and int(sel['per_se'], 0) == bits
                  and int(sel['allowed'], 0) == allowed, 'ramp configuration')
            check(all(m >= 0 and not m & ~allowed for m in masks), 'unselected location')
            check(0 < sum(m.bit_count() for m in masks) <= groups, 'impossible coverage')
        else:
            engine, bit = divmod(target-1, 20)
            check(int(sel['se']) == engine and int(sel['mask'], 0) == 1 << bit, 'selection')
            check(masks[engine] == 1 << CODES[bit//2] and masks[1-engine] == 0, 'placement')
        output.append(masks)
    check(int(end['seq']) == seq, 'final fence')
    return output


def selection_mask(text, target):
    """Call after audit has independently checked the full raw location."""
    pos = (target - 1) // 2
    engine, local = divmod(pos, 10)
    sa, wgp = divmod(CODES[local], 16)
    slot = engine * 2 + sa
    shift = (wgp & 7) * 4  # packed SIMD summary aliases WGP IDs 8 and 9
    union = 0
    fields = re.findall(r'shader119 trial=\d+ valid=\S+ .*? masks=(\S+)', text)
    check(len(fields) == 4, 'SIMD summary count')
    for field in fields:
        masks = [int(x, 0) for x in field.split('/')]
        check(len(masks) == 4 and all(v == 0 for i, v in enumerate(masks) if i != slot),
              'unexpected shader array')
        check(masks[slot] > 0 and not masks[slot] & ~(15 << shift), 'unexpected WGP slot')
        union |= masks[slot] >> shift
    return union


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--prefix', default='round133')
    parser.add_argument('--mode', choices=('even', 'odd', 'ramp', 'all', 'pairs'), default='all')
    args = parser.parse_args()
    targets = []
    if args.mode in ('even', 'all'):
        targets.extend(range(1, 41, 2))
    if args.mode == 'odd':
        targets.extend(range(2, 41, 2))
    if args.mode in ('ramp', 'all'):
        targets.extend(range(304, 321, 4))
    if args.mode == 'pairs':
        targets.extend(range(1, 41))
    total = 0
    previous = None
    for target in targets:
        try:
            path = args.directory / f'{args.prefix}-target-{target}.log'
            text = path.read_text()
            counts = audit(text, target)
            if args.mode == 'pairs':
                begin, = re.findall(r'bound122 begin target=\d+ seq=(\d+)', text)
                end, = re.findall(r'bound122 end target=\d+ seq=(\d+)', text)
                check(previous is None or previous == begin, 'nonconsecutive batches')
                previous = end
                simds = selection_mask(text, target)
                if target % 2:
                    first = simds
                else:
                    check(first.bit_count() == simds.bit_count() == 2 and first | simds == 15,
                          'overlapping or incomplete SIMD coverage')
                    print('WGP position', target // 2 - 1, hex(first), hex(simds))
        except (OSError, KeyError, ValueError):
            raise SystemExit(f'Check failed for target {target}') from None
        total += 1920 if target >= 304 else 43520
        print(target, *(a.bit_count()+b.bit_count() for a, b in counts))
    print('Checked sums', total)


if __name__ == '__main__':
    main()
