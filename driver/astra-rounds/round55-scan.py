from pathlib import Path
root=Path('extracted')
groups={'smu':list((root/'smu/body').glob('*.bin')),'abl':list((root/'psp/abl-all-full').glob('*.bin'))}
for pattern in ['4700s-c03--*.dump','bc250-3-00-bin-*.dump']:
    d,=(root/'uefi').glob(pattern)
    groups[d.name]=[p for p in d.rglob('body.bin') if 'PE32 image' in p.parent.name or 'TE image' in p.parent.name]
values=(0x50114,0x30300164,0x30300160,0x3030015c,0x30300130,0x3030014c,0x8db00301,0x40023)
print('literal search',*map(hex,values))
for group,paths in groups.items():
    print(group,len(paths))
    for p in sorted(paths):
        data=p.read_bytes()
        for v in values:
            off=data.find(v.to_bytes(4,'little'))
            if off>=0: print('first match',p.parent.parent.name,p.name,hex(v),hex(off))
