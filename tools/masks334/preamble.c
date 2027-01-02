#include "ac_cmdbuf.h"
#include "ac_pm4.h"
#include "ac_shader_util.h"
#include "sid.h"
#include <stdio.h>
#include <stdlib.h>
#define REQUIRE(x) do { if(!(x)){fprintf(stderr,"failed at %d\n",__LINE__);return 1;} }while(0)
static int lookup(const struct ac_pm4_state *p,unsigned reg,unsigned *value,unsigned *idx){
   unsigned found=0;
   for(unsigned i=0;i<p->ndw;) {
      const uint32_t *dw=p->pm4+i;
      unsigned len=((dw[0]>>16)&0x3fff)+2,op=(dw[0]>>8)&255;
      if(dw[0]>>30!=3 || len>p->ndw-i)return -1;
      if(op==PKT3_SET_SH_REG || op==PKT3_SET_SH_REG_INDEX){
         const unsigned first=0xb000+4*(dw[1]&0xffff);
         if(reg>=first && (reg-first)/4<len-2){
            *value=dw[2+(reg-first)/4];*idx=dw[1]>>28;found++;
         }
      }
      i+=len;
   }
   return found;
}
#ifndef MIRROR
#define MIRROR 0
#endif
int main(void){
   unsigned cases=0;
   for(unsigned mask=1;mask<256;++mask)
     for(unsigned board=0;board<3;++board)
       for(unsigned effective=0;effective<=1;++effective)
         for(unsigned compute=0;compute<=1;++compute){
           struct radeon_info info={.pci_id=0x13fd+board,.family=CHIP_GFX1013,.gfx_level=GFX10,
               .spi_cu_en=mask,.spi_cu_en_has_effect=effective,.max_se=2,.has_graphics=true};
           struct ac_preamble_state state={0};
           struct ac_pm4_state *cs=ac_pm4_create_sized(&info,false,64,compute);
           REQUIRE(cs);
           ac_init_compute_preamble_state(&state,cs);
           ac_pm4_finalize(cs);
           unsigned value=0,idx=0;
           unsigned expected=board ? mask*65537u : (effective && (mask&3)==3 ? 3 : 1);
           if(MIRROR && board==1 && mask==15 && effective)expected=3;
           REQUIRE(lookup(cs,0xb858,&value,&idx)==1 && value==expected);
           REQUIRE(lookup(cs,0xb85c,&value,&idx)==1 && value==expected);
           free(cs);
           ++cases;
         }
   printf("PASS %u compute packet cases\n",cases);
   for(int a=0;a<2;a++){
      struct radeon_info info={.pci_id=0x13fd+a,.family=CHIP_GFX1013,.gfx_level=GFX10,
         .spi_cu_en=15,.spi_cu_en_has_effect=true,.min_good_cu_per_sa=a?6:10,
         .max_good_cu_per_sa=a?6:10,.max_se=2,.has_graphics=true};
      const struct ac_preamble_state state={0};
      struct ac_pm4_state *ps=ac_pm4_create_sized(&info,false,512,false);
      REQUIRE(ps);
      ac_init_graphics_preamble_state(&state,ps);
      ac_pm4_finalize(ps);
      unsigned val=0,idx=0;
      REQUIRE(lookup(ps,0xb01c,&val,&idx)==1);
      printf("%04x PS word=%08x index=%u mask=%04x\n",info.pci_id,val,idx,val&65535);
      REQUIRE((val&65535)==15);
      for(unsigned q=0;q<2;q++){
         struct ac_pm4_state *cs=ac_pm4_create_sized(&info,false,64,q);
         REQUIRE(cs);
         ac_init_compute_preamble_state(&state,cs);
         ac_pm4_finalize(cs);
         for(unsigned i=0;i<4;i++){
            REQUIRE(lookup(cs,0xb858+4*(i+(i>=2)),&val,&idx)==1);
            REQUIRE(val==(i<2?(a && !MIRROR?0xf000f:3):0));
            if(!i)printf("queue=%u SE0/1 compute=%08x\n",q,val);
         }
         free(cs);
      }
      free(ps);
      for(int scratch=0;scratch<2;scratch++){
         unsigned late,mask;
         ac_compute_late_alloc(&info,true,false,scratch,&late,&mask);
         val=ac_apply_cu_en(S_00B21C_CU_EN(mask)|S_00B21C_WAVE_LIMIT(0x3f),C_00B21C_CU_EN,0,&info);
         printf("NGG scratch=%d mask=%04x late_before_override=%u\n",scratch,val&65535,late);
         REQUIRE((val&65535)==(scratch?15:3));
      }
   }
}
