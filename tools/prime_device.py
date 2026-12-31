"""Resolve a non-boot GPU for clients of the cyan_compute DRM interface."""
import os
from pathlib import Path
from cyan_compute import Device

def select_node(env=None, root=Path('/sys/class/drm')):
    env = os.environ if env is None else env
    keys = [env[k] for k in ('DRI_PRIME','prime') if k in env]
    if not keys or len(set(keys)) != 1:
        raise ValueError('Set DRI_PRIME=1 or prime=1 without conflicting selectors')
    candidates = []
    for path in root.glob('renderD*'):
        dev = path/'device'
        if not (dev/'boot_vga').exists() or (dev/'boot_vga').read_text().strip() != '0':
            continue
        pci = 'pci-' + dev.resolve().name.replace(':','_').replace('.','_')
        if keys[0] in ('1',pci):
            candidates.append((path,dev))
    if len(candidates) != 1:
        raise ValueError('Select one non-boot GPU explicitly with DRI_PRIME=pci-DDDD_BB_DD_F')
    path,dev = candidates[0]
    if [int((dev/k).read_text(),16) for k in ('vendor','device')] != [0x1002,0x13fd]:
        raise ValueError('Selected device is not the 4700S')
    return '/dev/dri/'+path.name

def open_prime():
    gpu = Device(select_node())
    if gpu.minor != 8:
        gpu.close()
        raise RuntimeError('Expected cyan_compute 1.8')
    return gpu
