"""Compile policy and list changes from the patched source. No device I/O."""
from pathlib import Path
import tempfile,subprocess,sys
d=Path(sys.argv[1])
s=(d/'amdgpu_ids.c').read_text()
ib=(d/'amdgpu_ib.c').read_text()
a=s.index('static bool native218_first_id(')
policy=s[a:s.index('\n}',a)+2]
b=s.index('if (native218_first_id(adev')
move=s[b:s.index('\n\t\t}',b)+4]
assert s.index('list_add_tail(&id_mgr->ids[j].list') < b
assert 'list_for_each_entry_reverse((*idle), &id_mgr->ids_lru, list)' in s
assert 'list_first_entry(&id_mgr->ids_lru' in s
assert ib.index('amdgpu_fence_save_wptr(af)')<ib.index('vm218 precommit')<ib.index('amdgpu_ring_commit(ring)')
assert 'int vmid = AMDGPU_JOB_GET_VMID(job)' in ib
code=r'''
#include <stdio.h>
#include <stdbool.h>
#include <assert.h>
#include <stddef.h>
struct node {struct node *next,*prev;unsigned id;};
struct mgr {struct {struct node list;} ids[16];struct node ids_lru;unsigned num_ids;};
struct pci {unsigned device;};
struct amdgpu_device {struct pci *pdev; bool bound;};
static bool prime_first_id218,prime_low_ids205;
#define AMDGPU_GFXHUB(x) (x)
#define native199_binding(a) ((a)->bound)
#define dev_info(...) ((void)0)
static void add(struct node *n,struct node *h){
 n->prev=h->prev; n->next=h; h->prev->next=n; h->prev=n;
}
static void list_move_tail(struct node *n,struct node *h){
 n->prev->next=n->next;n->next->prev=n->prev;add(n,h);
}
''' +policy+'''
int main(void){
 unsigned checked=0;
 for(unsigned bits=0;bits<32;bits++)for(unsigned count=2;count<=16;count++){
    struct pci p={bits&1?0x13fd:0x13fe};
    struct amdgpu_device dev={&p,!!(bits&2)}, *adev=&dev;
    prime_first_id218=bits&4;prime_low_ids205=bits&8;
    unsigned i=!!(bits&16);
    struct mgr m={.num_ids=count}, *id_mgr=&m;
    struct node *h=&m.ids_lru;
    h->next=h->prev=h;
    for(unsigned j=1;j<count;j++){m.ids[j].list.id=j;add(&m.ids[j].list,h);}
''' +move+'''
    bool on=bits==15 && count==4;
    assert(h->prev->id==(on?1:count-1));
    unsigned seen=0;
    for(struct node *n=h->next;n!=h;n=n->next){
       assert(n->prev->next==n && n->next->prev==n && n->id && n->id<count);
       assert(!(seen&(1u<<n->id)));seen|=1u<<n->id;
    }
    assert(seen==(1u<<count)-2);
    if(on)assert(h->prev->prev->id==3 && h->next->id==2);
    checked++;
 }
 printf("PASS %u VMID preference and list membership cases\\n",checked);
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=Path(td)/'test'
    subprocess.run(['cc','-x','c','-Wall','-Werror','-fanalyzer','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
