from pathlib import Path
import contextlib,io
exec(Path('round133-check.py').read_text().split('if __name__')[0])
def reject(s,t):
 try:verify(s,t)
 except (AssertionError,ValueError):return
 raise RuntimeError(t)
with contextlib.redirect_stdout(io.StringIO()):
 for t in range(910,914):
    pg=[0x800000,0x800008,0x800000,0x800008][t-910]
    spi=[65535,65535,31,31][t-910]
    s=f'bound122 begin target={t} seq=9 wide=1\n'
    s+=''.join(f'wake132 bank={b} cc=0xffe00000 spi={spi:#x} aon=0x1f\n' for b in range(4))
    s+=f'wake132 mode={t} pg={pg:#x} lb=0x1f max=0x14 rc=0\nbound122 end target={t} seq=9 rc=0'
    verify(s,t)
    reject(s.replace('bank=3','bank=2'),t)
    reject(s.replace('pg=0x8','pg=0x0'),t)
 for t in [*range(1,41),304,308,312,316,320]:
    s=f'bound122 begin target={t} seq=9 wide=1\n'
    ramp=t>=304
    idx=(t-1)//2
    for i,n in enumerate([128,256,512,1024] if ramp else [512,2048,8192,32768],1):
        m=[0,0]
        if ramp:
            a=(t-300)//4
            bits=sum(0x401<<(2*j) for j in range(a))
            allowed=sum(1<<j for j in set(raw[:a]+raw[5:5+a]))
            s+=f'ramp132 target={t} groups={n//32} per_se={bits:#x} allowed={allowed:#x}\n'
            m=[1,1]
        else:m[idx//10]=1<<raw[idx%10]
        if not ramp:s+=f"select133 target={t} se={idx//10} mask={1<<((t-1)%20):#x}\n"
        def val(j):return ((0x9e3779b9*(j+1)^i)+(0x7f4a7c15*(j^0x1357)+i-1))%2**32
        seq=9+2*i
        s+=f'sched119 trial={i} start={seq-2} emitted={seq} completed={seq} status=1 mapping={seq-1} verified=1 vmid=7\n'
        s+=f'raw132 target={t} trial={i} se0={m[0]:#x} se1={m[1]:#x}\n'
        s+=f'shader119 trial={i} valid={n}/{n} missing=0 inconsistent=0 guard_changes=0 outside=0 first={val(0):#x} last={val(n-1):#x} seq={seq} check=0 wrong=0\n'
    s+=f'credits=0 rc=0\nbound122 end target={t} seq=17 rc=0\n'
    verify(s,t)
    for k in ('wrong=0','outside=0','completed=11','first=','se0=','guard_changes=0'):
        reject(s.replace(k,k+'99',1),t)
print('PASS 4 policy, 40 individual and 5 ramp fixtures, 278 negative cases')
