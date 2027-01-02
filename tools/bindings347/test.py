from pathlib import Path
import runpy
v=runpy.run_path(str(Path(__file__).with_name('validate.py')))
rows=[s if s!='BACK347' else 'BACK347 1 1 1 1 0 1 1 0' for s in v['expected']()]
text='\n'.join(rows)
v['check'](text)
bad=[text+'\n'+rows[-1],text.rsplit('\n',1)[0],text.replace('262144','12',1),
     text.replace('65536','65535',1),text.replace('10923','1',1)]
for i in range(8):
    flags=rows[4].split()
    flags[i+1]=str(1-int(flags[i+1]))
    bad.append(text.replace(rows[4],' '.join(flags),1))
for case in bad:
    try: v['check'](case)
    except ValueError: continue
    raise RuntimeError('accepted malformed trace')
print('Rejected',len(bad),'malformed profiles')
