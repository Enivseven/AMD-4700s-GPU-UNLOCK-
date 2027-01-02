#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include <assert.h>
enum {N=1797, TRAIN=1500};
static unsigned char rows[N][65];
static uint32_t seed=360;
static uint32_t rnd(void){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;}
static float kernel[6][16],bias[6],w[10][54],b[10],h[54],z[10];
static float pixel(int r,int p,int i){
 return rows[r][(p/3*2+i/4)*8+p%3*2+i%4]/16.f;
}
static int forward(int r){
 for(int c=0;c<6;c++)for(int p=0;p<9;p++){
  float s=0;
  for(int i=0;i<16;i++)s+=pixel(r,p,i)*kernel[c][i];
  h[c*9+p]=fmaxf(0,s+bias[c]);
 }
 int best=0;
 for(int k=0;k<10;k++){
  float s=0;
  for(int j=0;j<54;j++)s+=h[j]*w[k][j];
  z[k]=s+b[k];if(z[k]>z[best])best=k;
 }
 return best;
}
int main(void){
 assert(fread(rows,65,N,stdin)==N);
 int order[TRAIN];
 for(int r=0;r<TRAIN;r++)order[r]=r;
 for(int c=0;c<6;c++)for(int i=0;i<16;i++)kernel[c][i]=((rnd()%65536)/32768.f-1.f)*.6f;
 for(int k=0;k<10;k++)for(int j=0;j<54;j++)w[k][j]=((rnd()%65536)/32768.f-1.f)*.33f;
 for(int e=0;e<36;e++){
  for(int i=TRAIN-1;i>0;i--){int j=rnd()%(i+1),t=order[i];order[i]=order[j];order[j]=t;}
  float lr=.022f/(1+.08f*e);
  for(int q=0;q<TRAIN;q++){
   int r=order[q],best=forward(r);
   float sum=0,g[10],gh[54]={0};
   for(int k=0;k<10;k++)sum+=(g[k]=expf(z[k]-z[best]));
   for(int k=0;k<10;k++){
    float d=g[k]/sum-(rows[r][64]==k);
    for(int j=0;j<54;j++){gh[j]+=d*w[k][j];w[k][j]-=lr*d*h[j];}
    b[k]-=lr*d;
   }
   for(int c=0;c<6;c++)for(int p=0;p<9;p++)if(h[c*9+p]>0){
    float d=lr*gh[c*9+p];bias[c]-=d;
    for(int i=0;i<16;i++)kernel[c][i]-=d*pixel(r,p,i);
   }
  }
 }
 fwrite(kernel,1,sizeof(kernel),stdout);fwrite(bias,1,sizeof(bias),stdout);
 fwrite(w,1,sizeof(w),stdout);fwrite(b,1,sizeof(b),stdout);
 int good=0;
 for(int r=TRAIN;r<N;r++){
  good+=forward(r)==rows[r][64];fwrite(z,1,sizeof(z),stdout);
 }
 fprintf(stderr,"host held-out %d/%d\n",good,N-TRAIN);
}
