"""Verify the RGB readback with alpha set to 255 from eight XCB window captures."""
from pathlib import Path
import hashlib,sys
poses=bytes([0,5,10,15,20,25,30,31])
if sys.argv[1:] == ['prepare']:
    Path('angles.bin').write_bytes(poses)
else:
    data=Path(sys.argv[1]).read_bytes()
    if len(data)!=128*96*4*len(poses) or hashlib.sha256(data).hexdigest()!='7b5e824f6263e256d7d37892da566d12bb96bdc0527eeeb53ddd5506e0fe2397':
        raise ValueError('incomplete or different capture')
    print('PASS 8 window frames, 98304 pixels match saved depth reference')
