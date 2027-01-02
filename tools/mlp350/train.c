#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include <assert.h>
enum {N=1797, TRAIN=1500};
static unsigned char rows[N][65];
static uint32_t seed=337;
static uint32_t rnd(void){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;}
static const int dims[]={64,64,48,32,10};
static float x[5][64],g[5][64],w[4][64][64],b[4][64];
static int forward(int r){
 for(int i=0;i<64;i++)x[0][i]=rows[r][i]/16.f;
 for(int k=0;k<4;k++)for(int j=0;j<dims[k+1];j++){
  float s=0;
  for(int i=0;i<dims[k];i++)s+=x[k][i]*w[k][j][i];
  s+=b[k][j];
  x[k+1][j]=(k==3||s>0)?s:0;
 }
 int best=0;
 for(int j=1;j<10;j++)if(x[4][j]>x[4][best])best=j;
 return best;
}
int main(void){
 assert(fread(rows,65,N,stdin)==N);
 int order[TRAIN];
 for(int r=0;r<TRAIN;r++)order[r]=r;
 for(int k=0;k<4;k++)for(int j=0;j<dims[k+1];j++)for(int i=0;i<dims[k];i++)
  w[k][j][i]=((rnd()%65536)/32768.f-1.f)*sqrtf(6.f/dims[k]);
 for(int e=0;e<32;e++){
  for(int i=TRAIN-1;i>0;i--){int j=rnd()%(i+1),t=order[i];order[i]=order[j];order[j]=t;}
  float lr=.018f/(1+.08f*e);
  for(int q=0;q<TRAIN;q++){
   int r=order[q],best=forward(r);
   float sum=0;
   for(int j=0;j<10;j++)sum+=(g[4][j]=expf(x[4][j]-x[4][best]));
   for(int j=0;j<10;j++)g[4][j]=g[4][j]/sum-(rows[r][64]==j);
   for(int k=3;k>=0;k--){
    for(int i=0;i<dims[k];i++)g[k][i]=0;
    for(int j=0;j<dims[k+1];j++){
     float d=g[k+1][j];
     if(k!=3 && x[k+1][j]<=0)continue;
     for(int i=0;i<dims[k];i++){
      g[k][i]+=d*w[k][j][i];
      w[k][j][i]-=lr*d*x[k][i];
     }
     b[k][j]-=lr*d;
    }
   }
  }
 }
 for(int k=0;k<4;k++){
  for(int j=0;j<dims[k+1];j++)fwrite(w[k][j],4,dims[k],stdout);
  fwrite(b[k],4,dims[k+1],stdout);
 }
 int good=0;
 for(int r=TRAIN;r<N;r++){
  good+=forward(r)==rows[r][64];
  fwrite(x[4],4,10,stdout);
 }
 fprintf(stderr,"host held-out %d/%d\n",good,N-TRAIN);
}
