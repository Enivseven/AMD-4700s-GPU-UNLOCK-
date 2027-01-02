#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <assert.h>
typedef uint32_t nir_def;
typedef void nir_builder;
#define val(x) (&(uint32_t){(x)})
#define nir_channel(b,a,i) ((a)+(i))
#define nir_imm_int(b,x) val(x)
#define nir_iadd_imm(b,x,y) val(*(x)+(y))
#define nir_ult_imm(b,x,y) val(*(x)<(y))
#define nir_iand(b,x,y) val(*(x)&*(y))
#define nir_uge(b,x,y) val(*(x)>=*(y))
#define nir_iadd(b,x,y) val(*(x)+*(y))
#define nir_imul(b,x,y) val(*(x)**(y))
#define nir_ushr_imm(b,x,y) val(*(x)>>(y))
/* Return by value because a simulated definition is a local compound literal. */
#include "check.inc"
int main(void){
   uint32_t v[]={0,1,2,63,64,65,255,256,320,512,1023,16383,16384,16385,65535,65536,262080,262144,UINT32_MAX};
   unsigned n=sizeof v/sizeof *v, cases=0,accepted=0;
   for(unsigned i=0;i<n;i++)for(unsigned j=0;j<n;j++)
   for(unsigned k=0;k<n;k++)for(unsigned l=0;l<n;l++)for(unsigned mip=0;mip<2;mip++){
      uint32_t a[8]={0,0,0,0,v[i],v[j],v[k],v[l]};
      uint64_t base=mip?v[l]:0;
      uint64_t end=(base+v[i]+(uint64_t)(v[j]-1)*v[k])*4;
      bool legal=v[i]&&v[i]<=16384&&v[j]&&v[j]<=16384&&v[k]>=v[i]&&v[k]<65536&&base<262144;
      uint32_t lengths[]={0,1,end-1,end,end+1,UINT32_MAX};
      for(unsigned t=0;t<6;t++){
         a[2]=lengths[t];
         bool got=cyan_level_fits336(NULL,a,mip);
         assert(got==(legal&&end<=a[2]));
         accepted+=got;cases++;
      }
   }
   printf("%u checks, %u accepted\n",cases,accepted);
}
