from pathlib import Path
import sys
def verify(log,device,mode):
    if device not in ('BC250','4700S') or mode not in ('first','all'):
        raise ValueError('unsupported selection')
    lines=log.splitlines()
    pci='1002:13fd' if device=='4700S' else '1002:13fe'
    if sum(s.startswith('Vulkan first device '+pci+' ') for s in lines)!=1:
        raise ValueError('device identity')
    if device=='4700S' and 'compute family=1 queues=1 flags=0xe' not in lines:
        raise ValueError('dedicated queue')
    n=57 if mode=='all' else 1
    expected=[s for i in range(n) for s in (f'submit batch={i}',f'complete batch={i} checked=1344 guards=64')]
    if [s for s in lines if 'batch=' in s]!=expected:
        raise ValueError('sequence or output integrity')
    if mode=='all' and lines[-1]!=device+' PASS predictions=1797 correct=1724 accuracy=95.94%':
        raise ValueError('accuracy')
    if mode=='first' and not lines[-1].startswith(device+' PASS predictions=32 correct='):
        raise ValueError('missing completion')
    print(lines[-1])
if __name__=='__main__':
    verify(Path(sys.argv[1]).read_text(),*sys.argv[2:])
