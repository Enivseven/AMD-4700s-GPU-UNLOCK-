from pathlib import Path
import subprocess as sp
import sys
r=Path(sys.argv[1])/'Quake'
s=(r/'gl_draw.c').read_text()
h=(r/'draw.h').read_text()
def body(name):
 a=s.index('void '+name+' (')
 return s[a:s.index('\n}',a)+2]
code="""
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
typedef unsigned char byte;
typedef int VkBuffer;
typedef uint64_t VkDeviceSize;
typedef struct {float position[3],texcoord[2];byte color[4];} basicvertex_t;
static basicvertex_t out[4096*6],reference[4096*6];
static unsigned used,draws;
static unsigned char *R_VertexAllocate(unsigned bytes,VkBuffer *b,VkDeviceSize *o){
 assert(bytes && bytes<=256*6*sizeof(*out));
 assert(used+bytes/sizeof(*out)<=4096*6);
 *b=1;*o=used*sizeof(*out);
 return (byte*)&out[used];
}
#define vk_cmd_bind_vertex_buffers(...) noop()
#define vk_cmd_bind_descriptor_sets(...) noop()
#define R_BindPipeline(...) ((void)0)
#define vk_cmd_draw(c,n,m,v,i) submit(n)
static void submit(unsigned n){assert(n&&n%6==0&&n<=1536);draws++;used+=n;}
static void noop(void){}
static struct {void (*noop)(void);void (*submit)(unsigned);} vulkan_globals={noop,submit};
"""
code+=h[h.index('// A local batch'):h.index('void    Draw_Pic')]
code+='\n'.join(body(fn) for fn in ['Draw_FillCharacterQuad','Draw_Character','Draw_FlushGlyphs','Draw_AppendGlyph'])
code+="""
int main(void){
 int cases=0;
 int lengths[]={0,1,2,255,256,257,511,512,513,4096};
 for(unsigned k=0;k<sizeof lengths/sizeof *lengths;k++)for(int mode=0;mode<5;mode++){
  draw_text_batch_t store={0};
  unsigned baseline=0;
  for(int batch=0;batch<=1;batch++){
   draws=used=0;
   for(int i=0;i<lengths[k];i++){
    int c=mode==0?32:mode==1?255:mode==2?0:mode==3?i-200:i%256;
    int y=mode==4?i%17-9:8;
    Draw_AppendGlyph(batch?&store:NULL,(i%45)*8,y,c);
   }
   Draw_FlushGlyphs(&store);
   assert(store.count==0);
   if(!batch){baseline=used;memcpy(reference,out,used*sizeof(*out));memset(out,0,sizeof(out));}
   else{assert(used==baseline&&draws==(baseline/6+255)/256);assert(!memcmp(reference,out,used*sizeof(*out)));cases++;}
  }
 }
 printf("PASS %d glyph comparisons\\n",cases);
}
"""
import os
os.chdir(sys.argv[2])
Path('check.c').write_text(code)
sp.run(['gcc','-O1','-Wall','-Werror','-fsanitize=undefined','-fsanitize-undefined-trap-on-error','check.c','-o','check'],check=True)
sp.run(['./check'],check=True)
