"""Pack the published steering model as two 16x16 little-endian FP32 matrices."""
from pathlib import Path
import struct,json,sys
weights=json.loads(Path(__file__).with_name('steering.json').read_text())
assert len(weights)==2 and all(len(w)==256 for w in weights)
sys.stdout.buffer.write(struct.pack('<512f',*weights[0],*weights[1]))
