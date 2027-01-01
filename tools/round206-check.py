from pathlib import Path
import tempfile,subprocess
src=Path(__file__).with_name('ac_cmdbuf.c').read_text()
a=src.index('   const bool narrow =')
b=src.index(';',src.index('const uint32_t compute_cu_en',a))+1
code='''
#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#define CHIP_GFX1013 1
#define S_00B858_SH0_CU_EN(x) ((x)&65535u)
#define S_00B858_SH1_CU_EN(x) ((uint32_t)(x)<<16)
struct info { unsigned pci_id, family, spi_cu_en_has_effect, spi_cu_en; };
static uint32_t mask(struct info *info){
'''+src[a:b]+'''
return compute_cu_en;
}
int main(void){
 struct info x={0x13fd,1,0,~0u};
 assert(mask(&x)==1);
 x.spi_cu_en_has_effect=1;
 x.spi_cu_en=15;
 assert(mask(&x)==0x000f000fu);
 x.pci_id=0x13fe;
 assert(mask(&x)==0x000f000fu);
 x.spi_cu_en_has_effect=0;
 x.spi_cu_en=~0u;
 assert(mask(&x)==~0u);
 x.pci_id=0x13fd;x.family=0;
 assert(mask(&x)==~0u);
}
'''
with tempfile.TemporaryDirectory() as d:
 exe=d+'/check'
 subprocess.run(['gcc','-Wall','-Werror','-x','c','-o',exe,'-'],input=code,text=True,check=True)
 subprocess.run([exe],check=True)
 print('PASS 13fd default and explicit compute mask, BC-250 and other ASIC controls')
