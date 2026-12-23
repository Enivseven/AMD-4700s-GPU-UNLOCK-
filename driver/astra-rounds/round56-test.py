from pathlib import Path
import tempfile,runpy,struct,contextlib,io
s=runpy.run_path(str(Path(__file__).with_name('round56-prebind.py')))
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    p=root/s['PCI']
    (p/'power').mkdir(parents=True)
    boot=root/'proc/sys/kernel/random/boot_id'
    boot.parent.mkdir(parents=True)
    boot.write_text('fixture')
    for k,v in [('vendor','0x1002'),('device','0x13fe'),('power_state','D0'),('power/runtime_status','active')]:
        (p/k).write_text(v)
    bar=bytearray(524288)
    for off,value in [(0x378c,512),(0x14c,512),(0x15c,0x40023),(0x160,20),(0x164,0x8db00301),(0x58184,0x80000000),(0x58200,0x80020000)]:
        struct.pack_into('<I',bar,off,value)
    (p/'resource5').write_bytes(bar)
    (p/'config').write_bytes(struct.pack('<HHH',0x1002,0x13fe,3))
    def run(reason=None):
        with contextlib.redirect_stdout(io.StringIO()):
            try: value=s['capture'](root)
            except SystemExit as e:
                assert reason and reason in str(e),e
                return
            assert not reason and list(value.values())==[512,512,0x40023,20,0x8db00301,0x80000000,0x80020000]
    run()
    assert (p/'resource5').read_bytes()==bar
    (p/'driver').symlink_to('absent')
    run('driver present')
    (p/'driver').unlink()
    module=root/'sys/module/amdgpu'
    module.mkdir(parents=True)
    run('driver present')
    module.rmdir()
    for k,v in [('device','0x13fd'),('vendor','0xffff'),('power_state','D3cold'),('power/runtime_status','suspended')]:
        old=(p/k).read_text()
        (p/k).write_text(v)
        run('unexpected '+k)
        (p/k).write_text(old)
    (p/'config').write_bytes(struct.pack('<HHH',0x1002,0x13fe,1))
    run('decode mismatch')
    (p/'config').write_bytes(struct.pack('<HHH',0x1002,0x13fe,3))
    (p/'resource5').write_bytes(bar[:-4])
    run('BAR size')
    struct.pack_into('<I',bar,0x164,0xffffffff)
    (p/'resource5').write_bytes(bar)
    run('unavailable')
print('PASS synthetic capture, unchanged BAR and nine rejection cases')
