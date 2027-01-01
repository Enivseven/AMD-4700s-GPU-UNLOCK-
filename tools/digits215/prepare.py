from pathlib import Path
from hashlib import sha256
import zipfile
if sha256(Path('digits.zip').read_bytes()).hexdigest()!='0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0':
    raise ValueError('unexpected UCI archive')
with zipfile.ZipFile('digits.zip') as z:
    for name,n in [('tra',3823),('tes',1797)]:
        rows=[bytes(map(int,line.split(b','))) for line in z.read('optdigits.'+name).splitlines()]
        if len(rows)!=n or any(len(row)!=65 or max(row[:-1])>16 or row[-1]>9 for row in rows):
            raise ValueError(name)
        Path(name+'.bin').write_bytes(b''.join(rows))
