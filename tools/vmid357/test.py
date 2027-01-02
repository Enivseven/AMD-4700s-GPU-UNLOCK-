from pathlib import Path
import tempfile,subprocess,sys
src=Path(sys.argv[1])
drv=(src/'amdgpu_drv.c').read_text()
stats=drv[drv.index('struct native317_counts {'):drv.index('MODULE_PARM_DESC(prime_progress317')]
gfx=(src/'gfx_v10_0.c').read_text()
assert gfx.count('native357_emit(ring, control);\n	amdgpu_ring_write(ring, control);')==2
ib=(src/'amdgpu_ib.c').read_text()
assert ib.index('native357_begin(ring, num_ibs)') < ib.index('amdgpu_ring_emit_ib(ring, job, ib, status)') < ib.index('native317_precommit(')
gmc=(src/'gmc_v10_0.c').read_text()
assert gmc.index('native198_record_fault(adev)')<gmc.index('native357_fault(adev, entry->vmid, status)')<gmc.index('if (!printk_ratelimit())',gmc.index('native198_record_fault(adev)'))
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/'stats.inc').write_text(stats)
    exe=p/'check'
    subprocess.run(['cc','-Wall','-Werror','-std=c11','-pthread','-I',str(p),'-I',str(src),str(Path(__file__).with_name('check.c')),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
import runpy
decode=runpy.run_path(str(Path(__file__).with_name('decode.py')))['decode']
sample='v=1 frozen=1 irq=3 status=0x30113d gfx=1,1,2,2,2,48,1,47,1,47 compute=1,1,1,1,2,7,1,6,0,0'
assert 'controls=consistent last_progress=vm stage' in decode(sample)[1]
assert 'controls=different' in decode(sample.replace(',2,48',',10,48'))[1]
assert 'controls=incomplete' in decode(sample.replace('2,2,2,48','2,1,2,48'))[1]
assert 'status id=None' in decode(sample.replace('0x30113d','0xffffffff'))[0]
assert 'last_progress=unsampled' in decode(sample)[2]
for bad in ('',sample+sample,sample.replace('irq=3','irq=0'),sample.replace('frozen=1','frozen=0'),sample.replace(',2,48',',65536,48'),sample.replace('2,2,2,48','2,1,10,48')):
    try: decode(bad)
    except ValueError: continue
    raise AssertionError('bad input accepted')
print('PASS decoder outputs and rejection checks')
