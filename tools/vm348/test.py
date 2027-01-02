"""Compile selected control flow from a patched amdgpu directory with CPU-only stubs."""
from pathlib import Path
import subprocess, sys, tempfile
base=Path(sys.argv[1])
vm=(base/'amdgpu_vm.c').read_text()
pt=(base/'amdgpu_vm_pt.c').read_text()
def extract(s,start,end):
    a=s.index(start)
    return s[a:s.index(end,a)]
gate=extract((base/'native348.h').read_text(),'static inline bool native348_cpu_vm','#endif')
write=extract(pt,'return params->vm->update_funcs->update(params, pt,','\n}')
step=extract(pt,'r = amdgpu_vm_pte_update_flags(params,','pe_start +=')
loop=extract(vm,'r = amdgpu_vm_ptes_update(&params,','kfree(tlb_cb);')
clear=extract(vm,'if (r && native348_cpu_vm(adev, vm))\n\t\t\tlist_add','\n\t\tif (r) {')
code=r'''
#include <stdbool.h>
#include <stddef.h>
#include <assert.h>
#include <stdio.h>
struct pci {int device;};
struct amdgpu_device {struct pci *pdev; bool bound;};
struct params;
struct ops {int (*update)(struct params*,int,int,int,int,int,int);
            int (*commit)(struct params*,void*);};
struct amdgpu_vm {struct ops *update_funcs; int freed;};
struct params {struct amdgpu_vm *vm; bool needs_flush;};
static int calls, fail, error, done, flush, drained, freed, hits;
static bool native199_binding(struct amdgpu_device *a){return a->bound;}
static int update(struct params *p,int t,int pe,int addr,int n,int incr,int flags){
    return ++calls == fail ? error : 0;
}
static int commit(struct params *p,void *f){assert(!done++);return 0;}
static struct ops amdgpu_vm_cpu_funcs={update,commit},sdma={update,commit};
''' +gate+'''
static int amdgpu_vm_pte_update_flags(struct params *params,int pt,int level,
  int pe,int addr,int count,int incr,int flags){'''+write+'''}
#define to_amdgpu_bo_vm(pt) (pt)
static struct amdgpu_device *adev;
static int amdgpu_vm_ptes_update(struct params *params,int start,int tmp,int addr,int flags){
    struct amdgpu_vm *vm=params->vm;
    struct {int level;} cursor={0};
    int r,pt=0,pe_start=0,dst=0,nptes=1,incr=1,upd_flags=0;
    for(int i=0;i<3;i++){
'''+step+'''
        hits++;
    }
    return 0;
}
#define AMDGPU_GPU_PAGE_SIZE 4096
#define amdgpu_res_next(c,n) ((void)0)
static void amdgpu_vm_tlb_flush(struct params *p,void *f,void *cb){
    assert(done==1 && !drained && cb); flush++;
}
static void amdgpu_vm_pt_free_list(struct amdgpu_device *a,struct params *p){
    assert(done==1 && (!p->needs_flush || flush==1));drained++;
}
static int run(struct amdgpu_vm *vm){
    struct params params={vm,false};
    int update_error=0, r=0,start=0,addr=0,flags=0;
    void *fence=NULL,*tlb_cb=&params;
    while(start<3){
        int tmp=start+1;
'''+loop+'''
    return r;
}
static void list_add(int *node,int *head){assert(!*head);*head=*node;}
#define amdgpu_vm_free_mapping(a,v,m,f) (freed++)
static void finish(struct amdgpu_vm *vm,int r){
    struct {int list;} node={42}, *mapping=&node;
'''+clear+'''
}
int main(void){
    struct pci p={0x13fd};
    struct amdgpu_device dev={&p,true};
    struct amdgpu_vm v={&amdgpu_vm_cpu_funcs,0};
    adev=&dev;
    int errors[]={-512,-12,-5};
    for(int i=0;i<3;i++) for(fail=0;fail<=9;fail++){
        calls=hits=done=flush=drained=freed=0;
        error=errors[i];
        int r=run(&v);
        assert(r==(fail?error:0) && calls==(fail?fail:9));
        assert(hits==(fail?fail-1:9) && done==1 && drained==1 && flush==!!fail);
        finish(&v,r);
        if(fail){assert(v.freed==42 && !freed);v.freed=0;finish(&v,0);}
        assert(!v.freed && freed==1);
    }
    dev.bound=false;assert(!native348_cpu_vm(adev,&v));
    dev.bound=true;p.device=0x13fe;assert(!native348_cpu_vm(adev,&v));
    dev.pdev=NULL;assert(!native348_cpu_vm(adev,&v));
    dev.pdev=&p;p.device=0x13fd;v.update_funcs=&sdma;assert(!native348_cpu_vm(adev,&v));
    puts("PASS 27 interrupted/error cases, 3 successful ranges, 4 exclusions");
}
'''
with tempfile.TemporaryDirectory() as d:
    exe=Path(d)/'check'
    subprocess.run(['cc','-std=c11','-Wall','-Werror','-O1','-fsanitize=undefined','-fsanitize-undefined-trap-on-error','-x','c','-','-o',str(exe)],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
